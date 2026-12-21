from flask import Flask,request,jsonify,g,send_file
from reports import *
from sync import update
import threading,datetime
app=Flask(__name__)
status='Ожидание'
def database():
    if 'db' not in g:g.db=connect()
    return g.db
@app.teardown_appcontext
def close(exc):
    if 'db' in g:g.db.close()
@app.get('/')
def home():return send_file('index.html')
@app.get('/board/<piece>')
def piece(piece):
    import chess.svg
    if piece not in list('prnbqkPRNBQK'):return '',404
    return chess.svg.piece(chess.Piece.from_symbol(piece)),200,{'Content-Type':'image/svg+xml'}
@app.get('/stats/<pool>')
def stats(pool):
    if pool not in labels:return '',404
    return jsonify(columns=columns,rows=report(database(),pool))
@app.get('/week')
def week():
    db=database()
    days=[]
    for i in reversed(range(7)):
        date=(datetime.date.today()-datetime.timedelta(days=i)).isoformat()
        n,w=db.execute("select count(*),sum(ok) from tries where date(t,'unixepoch','localtime')=?",(date,)).fetchone()
        s=db.execute('select seconds from study where day=?',(date,)).fetchone()
        days.append([date,n,w or 0,s[0] if s else 0])
    return jsonify(days=days,status=status)
@app.before_request
def guard():
    if request.method=='POST' and not request.is_json:return '',415
@app.post('/tick')
def tick():
    db=database()
    with db:
        db.execute("""insert into study values(date('now','localtime'),10)
        on conflict(day) do update set seconds=seconds+10""")
    return {}
@app.get('/task/<pool>')
def task(pool):
    db=database()
    row=db.execute("""with history as (select fen,max(t) last,sum(ok) wins from tries group by fen),
    cards as (select m.fen,count(*) freq,max(min(loss,400)+1000*(depth=16)) severity from evaluated m join sample using(id)
    where pool=? and loss>=100 group by m.fen)
    select m.fen,m.n,m.id,title,url,eco,freq,last from cards c join evaluated m using(fen)
    join sample using(id) left join history using(fen) where pool=? and loss>=100
    order by case when last is null then 1 when last+case when
    (select ok from tries where fen=m.fen order by t desc,rowid desc limit 1)=0 then 120
    else min(7,coalesce(wins,1))*86400 end<=unixepoch() then 0 else 2 end,
    case when last is not null then last end, freq desc,severity desc,random() limit 1""",(pool,pool)).fetchone()
    if not row:return {}
    b=chess.Board(row['fen'])
    game=chess.pgn.read_game(io.StringIO(db.execute('select pgn from games where id=?',(row['id'],)).fetchone()[0]))
    history=game.board().variation_san(list(game.mainline_moves())[:row['n']*2-1])
    return jsonify(**dict(row),history=history,pieces={chess.square_name(s):p.symbol() for s,p in b.piece_map().items()},legal=[m.uci() for m in b.legal_moves])
@app.post('/solve')
def solve():
    db=database()
    payload=request.json
    m=db.execute('select * from evaluated where id=? and n=? and loss>=100',(payload.get('id'),payload.get('n'))).fetchone()
    if not m:return {},404
    b=chess.Board(m['fen'])
    try:move=b.parse_uci(payload.get('move',''))
    except (ValueError,TypeError):return {},400
    if not move:return {},400
    san=b.san(move)
    def replay(moves):
        board=b.copy()
        frames=[]
        for uci in moves:
            step=board.parse_uci(uci)
            name=board.variation_san([step])
            board.push(step)
            frames.append(dict(name=name,pieces={chess.square_name(s):p.symbol() for s,p in board.piece_map().items()}))
        return frames
    with engine() as e:
        depth=max(14,m['depth'])
        cp,pv=evaluate(e,b,depth)
        line=b.variation_san([chess.Move.from_uci(x) for x in pv.split()])
        ideal=replay(pv.split())
        actual=b.copy()
        actual.push_uci(m['played'])
        played_cp,response=evaluate(e,actual,depth)
        original=replay([m['played']]+response.split())
        b.push(move)
        delta=0 if move.uci()==pv.split()[0] else max(0,cp-(played_cp if b==actual else evaluate(e,b,depth)[0]))
    ok=delta<=50
    with db:db.execute('insert into tries values(?,?,?,?)',(int(time.time()),m['fen'],san,ok))
    return jsonify(ideal=ideal,original=original,ok=ok,san=san,line=line,played=m['san'],delta=delta)
def refresh():
    global status
    while True:
        try:
            status='Сверка с Lichess и анализ'
            with contextlib.closing(connect()) as db:
                update(db)
                from review import review
                review(db)
                export(db)
            status='Обновлено '+time.strftime('%d.%m %H:%M')
        except Exception as exc:status='Ошибка обновления • '+str(exc)[:130]
        time.sleep(3600)
if __name__=='__main__':
    if not os.getenv('OFFLINE'):threading.Thread(target=refresh,daemon=True).start()
    else:status='Локальный режим'
    app.run(host='127.0.0.1',port=7880)

import os, sqlite3, re, io, time, shutil, json, urllib.request, urllib.error
from pathlib import Path
import chess, chess.engine, chess.pgn
os.chdir(Path(__file__).parent)
USER='SSMax788'
def connect():
    db=sqlite3.connect('trainer.db',timeout=40)
    db.row_factory=sqlite3.Row
    db.execute('pragma journal_mode=wal')
    db.executescript("""
    create table if not exists games(id text primary key,stamp text,pool text,black integer,result text,eco text,title text,url text,pgn text);
    create index if not exists selection on games(pool,black,stamp desc);
    create table if not exists scores(fen text primary key,cp integer,pv text);
    create table if not exists moves(id text,n integer,fen text,played text,san text,best text,line text,loss integer,primary key(id,n));
    create table if not exists verified(fen text,played text,cp integer,after integer,line text,primary key(fen,played));
    create view if not exists evaluated as
    select m.id,m.n,m.fen,m.played,m.san,m.best,coalesce(v.line,m.line) line,
    coalesce(max(0,v.cp-v.after),m.loss) loss,case when v.cp is null then 10 else 16 end depth
    from moves m left join verified v using(fen,played);
    create table if not exists done(id text primary key);
    create table if not exists tries(t integer,fen text,answer text,ok integer);
    create table if not exists study(day text primary key,seconds integer);
    create view if not exists sample as select * from (select *,row_number() over(partition by pool order by stamp desc,id desc) rn from games where black and pool in ('bullet','blitz')) where rn<=500;
    """)
    return db

def ingest(db,path):
    count=0
    with open(path) as f, db:
        raw=''
        for line in f:
            if line.strip():
                raw+=line
            elif raw and '\n\n' not in raw:
                raw+='\n'
            elif raw:
                h=chess.pgn.read_headers(io.StringIO(raw))
                assert USER.lower() in [h[k].lower() for k in ('White','Black')]
                assert raw.strip().endswith(h['Result'])
                tc=h.get('TimeControl','')
                pool='other'
                if h.get('Variant','Standard')=='Standard' and re.fullmatch(r'\d+\+\d+',tc):
                    a,i=map(int,tc.split('+'))
                    sec=a+40*i
                    pool='bullet' if 29<=sec<179 else 'blitz' if 179<=sec<479 else 'other'
                db.execute('insert into games values(?,?,?,?,?,?,?,?,?) on conflict(id) do update set pool=excluded.pool where pool!=excluded.pool',(h.get('GameId') or h['Site'].split('/')[-1],h['UTCDate']+' '+h['UTCTime'],pool,h['Black'].lower()==USER.lower(),h['Result'],h.get('ECO','?'),h.get('Opening','?'),h['Site'],raw))
                raw=''
                count+=1
        if raw.strip() and path.suffix=='.pgn':
            raise ValueError('Неполная последняя запись')
    return count

import subprocess, contextlib
@contextlib.contextmanager
def engine():
    with subprocess.Popen([os.getenv('STOCKFISH') or shutil.which('stockfish') or 'sf/usr/games/stockfish'],stdin=-1,stdout=-1,text=True) as e:
        print('uci\nisready',file=e.stdin,flush=True)
        for line in e.stdout:
            if line.startswith('readyok'):break
        try:yield e
        finally:print('quit',file=e.stdin,flush=True)

def evaluate(e,b,depth=10):
    if b.is_checkmate():return (100000 if b.turn else -100000),''
    if b.is_game_over():return 0,''
    print('position fen',b.fen(),'\ngo depth',depth,file=e.stdin,flush=True)
    result=None
    for line in e.stdout:
        if line.startswith('bestmove'):
            if result:return result
            break
        if ' score ' in line and ' pv ' in line and 'bound' not in line:
            kind,value=line.split(' score ')[1].split()[:2]
            cp=int(value)
            if kind=='mate':cp=(1 if cp>0 else -1)*(100000-abs(cp))
            result=(cp if not b.turn else -cp,' '.join(line.split(' pv ')[1].split()[:6]))
    raise RuntimeError('Stockfish не вернул оценку')
def score(db,e,b):
    key=b.fen()
    row=db.execute('select cp,pv from scores where fen=?',(key,)).fetchone()
    if row:return row[0],row[1]
    cp,pv=evaluate(e,b)
    db.execute('insert or ignore into scores values(?,?,?)',(key,cp,pv))
    db.commit()
    return cp,pv
def analyze(db):
    jobs=db.execute('select * from sample where id not in (select id from done) order by rn').fetchall()
    if not jobs:return
    with engine() as e:
        for i,g in enumerate(jobs):
            game=chess.pgn.read_game(io.StringIO(g['pgn']))
            if game.errors:raise ValueError(g['id'])
            b=game.board()
            batch=[]
            with db:
                cp,pv=score(db,e,b)
                for ply,m in enumerate(list(game.mainline_moves())[:30]):
                    before=b.copy()
                    b.push(m)
                    after,new=score(db,e,b)
                    if ply%2:
                        seq=[chess.Move.from_uci(x) for x in pv.split()]
                        loss=0 if m==seq[0] else max(0,cp-after)
                        batch.append((g['id'],ply//2+1,before.fen(),m.uci(),before.san(m),before.san(seq[0]),before.variation_san(seq),loss))
                    cp,pv=after,new
                db.executemany('insert or ignore into moves values(?,?,?,?,?,?,?,?)',batch)
                db.execute('insert or ignore into done values(?)',(g['id'],))
            if i%50==0:print(i+1,len(jobs),flush=True)


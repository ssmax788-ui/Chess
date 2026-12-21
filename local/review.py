from reports import *

def review(db):
    db.execute('create table if not exists verified(fen text,played text,cp integer,after integer,line text,primary key(fen,played))')
    rows=db.execute("""select fen,played from sample join moves using(id)
    where loss>=60 group by fen,played having count(*)>=2
    except select fen,played from verified""").fetchall()
    if not rows:return
    with engine() as e:
        for fen,played in rows:
            board=chess.Board(fen)
            cp,pv=evaluate(e,board,16)
            line=board.variation_san([chess.Move.from_uci(x) for x in pv.split()])
            board.push_uci(played)
            after=cp if pv.split()[0]==played else evaluate(e,board,16)[0]
            print(played,cp,after,line,flush=True)
            with db:db.execute('insert or ignore into verified values(?,?,?,?,?)',(fen,played,cp,after,line))

def repeats(db):
    return db.execute("""select m.fen,m.played,m.n,m.san,v.line,v.cp,v.after,
    group_concat(pool),group_concat(url),title,m.id from sample join moves m using(id) join verified v using(fen,played)
    where cp-after>=100 group by m.fen,m.played having count(*)>=2 order by count(*) desc,cp-after desc""").fetchall()
def history(db,row):
    game=chess.pgn.read_game(io.StringIO(db.execute('select pgn from games where id=?',(row['id'],)).fetchone()[0]))
    return game.board().variation_san(list(game.mainline_moves())[:2*row['n']-1])
if __name__=='__main__':
    db=connect()
    review(db)
    for r in repeats(db):print(r['pools'] if 'pools' in r.keys() else r[7],history(db,r),r['san'],r['line'])

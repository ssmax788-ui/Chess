import os,sys,json,chess,chess.pgn,io,sqlite3,re
from pathlib import Path
from collections import defaultdict,Counter
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'local'))
from core import connect,engine,evaluate
db=connect()
if not os.environ.get('STOCKFISH') and (root.parent/'trainer/sf/usr/games/stockfish').exists():os.environ['STOCKFISH']=str(root.parent/'trainer/sf/usr/games/stockfish')
cache=sqlite3.connect(root/'theory.db')
cache.execute('create table if not exists scores(k primary key,data)')
def score(e,b,d):
 k=str(d)+b.fen()
 r=cache.execute('select data from scores where k=?',(k,)).fetchone()
 if r:return json.loads(r[0])
 cp,pv=evaluate(e,b,d)
 with cache:cache.execute('insert into scores values(?,?)',(k,json.dumps([cp,pv])))
 return cp,pv
def make(e,b):
 side=b.turn
 steps=[]
 for i in range(4):
  if b.is_game_over():break
  cp,pv=score(e,b,13)
  m=b.parse_uci(pv.split()[0])
  alts={}
  for a in b.legal_moves:
   if a==m:continue
   san=b.san(a);b.push(a)
   av,seq=score(e,b,8)
   alts[a.uci()]=[max(0,av-cp if side else cp-av),seq.split()[:3],san,b.variation_san([chess.Move.from_uci(x) for x in seq.split()[:3]])]
   b.pop()
  for token in pv.split()[:2]:
   a=b.parse_uci(token)
   steps.append([token,b.san(a),alts if b.turn==side else None])
   b.push(a)
  if b.turn!=side:break
 return steps

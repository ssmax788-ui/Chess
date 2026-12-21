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
def score(b,d):
 k=str(d)+b.fen()
 r=cache.execute('select data from scores where k=?',(k,)).fetchone()
 if r:return json.loads(r[0])
 cp,pv=evaluate(e,b,d)
 with cache:cache.execute('insert into scores values(?,?)',(k,json.dumps([cp,pv])))
 return cp,pv
def make(b):
 side=b.turn
 steps=[]
 for i in range(4):
  if b.is_game_over():break
  cp,pv=score(b,13)
  m=b.parse_uci(pv.split()[0])
  alts={}
  for a in b.legal_moves:
   if a==m:continue
   san=b.san(a);b.push(a)
   av,seq=score(b,8)
   alts[a.uci()]=[max(0,av-cp if side else cp-av),seq.split()[:3],san,b.variation_san([chess.Move.from_uci(x) for x in seq.split()[:3]])]
   b.pop()
  for token in pv.split()[:2]:
   a=b.parse_uci(token)
   steps.append([token,b.san(a),alts if b.turn==side else None])
   b.push(a)
  if b.turn!=side:break
 return steps
groups=defaultdict(list)
for row in db.execute("""select id,title,pgn from games where pool in ('bullet','blitz') and (black and title like 'French Defense%' or not black and title like "Queen's Gambit Declined%") order by stamp desc"""):
 title=row['title']
 if 'Albin' in title:continue
 seq=re.sub(r'\{[^}]*\}|\d+\.+','',row['pgn'].split('\n\n')[1]).split()
 if len(seq)>=27:groups[title].append((row['id'],seq))
sets=[[],[],[]]
for t,prefix in enumerate(['French','Queen']):
 names=sorted([x for x in groups if x.startswith(prefix)],key=lambda x:-len(groups[x]))[:14]
 print(names,flush=True)
 seen=set()
 for j in range(8):
  for name in names:
   for id,seq in groups[name]:
    n=2*(4+j%6)+(1-t)
    key=' '.join(seq[:n])
    if key in seen or any(x[0]==id for x in sets[t]):continue
    seen.add(key);sets[t].append((id,name,seq,n));break
  if len(sets[t])>=48:break
 sets[t]=sets[t][:48]
for i,g in enumerate(json.load(open(root/'examples.json'))):
 for n in (11,15,19,23):
  sets[2].append((g['id'],i,[x[2] for x in g['moves']],n))
out=[]
print(list(map(len,sets)),flush=True)
with engine() as e:
 for t,items in enumerate(sets):
  for id,title,seq,n in items:
   b=chess.Board()
   for word in seq[:n]:b.push_san(word)
   fen=b.fen();past=b.variation_san([]);steps=make(b.copy())
   if len(steps)<5:continue
   real=[b.push_san(x).uci() for x in seq[n:n+4]]
   out.append(dict(topic=t,id=id,name=title,fen=fen,past=seq[:n],real=real,played=seq[n],line=steps))
   print(len(out),id,flush=True)
(root/'theory.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))

"""Generate searchable training records and audit counts without rerunning the engine."""
import sqlite3,zlib,json,chess,chess.pgn,io,re,math,time,sys,collections,gzip,csv
from pathlib import Path
src=sqlite3.connect('local/trainer.db')
scans=[sqlite3.connect('scan%d.db'%i,timeout=60) for i in range(3)]
directory=Path('mistakes')
directory.mkdir(exist_ok=True)
games=src.execute('select id,black,pool,substr(stamp,1,10) from games order by stamp desc,id').fetchall()
def chances(v):
 return 100/(1+math.exp(-0.00368208*max(-10000,min(10000,v))))
def compact(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False)
idx=[];stats=collections.Counter();shard={};group=0;counts=collections.Counter()
if '--wait' in sys.argv:
 out=gzip.open('full-analysis.csv.gz','wt',encoding='utf-8-sig')
 writer=csv.writer(out,delimiter=';')
 writer.writerow(['Партия','Дата','Цвет','Движок','Полуход','FEN','Сыграно UCI','Лучший вариант UCI','До сп','После сп','Ответ UCI','Потеря сп'])
for n,(gid,black,pool,stamp) in enumerate(games):
 if n%250==0:print(n,stats,flush=True)
 var=False
 while True:
  row=scans[n%2].execute('select payload from scan where id=?',(gid,)).fetchone()
  if not row:
   row=scans[2].execute('select payload from scan where id=?',(gid,)).fetchone()
   var=bool(row)
  if row:break
  if '--wait' not in sys.argv:break
  time.sleep(3)
 if not row:break
 pgn,title=src.execute('select pgn,title from games where id=?',(gid,)).fetchone()
 g=chess.pgn.read_game(io.StringIO(re.sub(r'\{[^}]*\}','',pgn)))
 ms=[m.uci() for m in g.mainline_moves()]
 assert not g.errors and (g.headers['Black'].lower()=='ssmax788')==bool(black)
 if var:pool='crazyhouse'
 if g.headers.get('Variant')=='From Position':pool='setup'

 steps=json.loads(zlib.decompress(row[0]))
 assert len(steps)==len(ms[black::2]),(gid,len(steps),len(ms))
 counts[pool]+=1;stats['games']+=1;stats['moves']+=len(steps)
 entries=[]
 for i,fen,played,cp,after,pv,reply in steps:
  assert ms[i]==played
  loss=max(0,cp-after)
  if '--wait' in sys.argv:writer.writerow(['https://lichess.org/'+gid,stamp,'чёрные' if black else 'белые','Fairy-Stockfish 11.1' if var else 'Stockfish 17',i+1,fen,played,pv,cp,after,reply,loss])
  if loss<50:continue
  delta=chances(cp)-chances(after)
  level=3 if delta>=30 else 2 if delta>=10 else 1
  stats['level'+str(level)]+=1
  entries.append([i,fen,cp,after,pv,reply,' '.join(ms[i:i+4]),level])
 if entries:
  stats['flagged']+=len(entries)
  stats['withFlags']+=1
  shard[gid]=[title,entries]
  idx.append([gid,stamp,black,pool,group,''.join(str(x[-1]) for x in entries)])
 if (n+1)%350==0 or n+1==len(games):
  (directory/('%03d.json'%group)).write_text(compact(shard))
  group+=1;shard={}
if '--wait' in sys.argv:
 out.close()
 assert len(games)==stats['games']==sum(d.execute('select count(*) from scan').fetchone()[0] for d in scans)
 print(stats,counts)
 (directory/'index.json').write_text(compact(idx))
 (directory/'report.json').write_text(compact(dict(stats,byPool=counts)))

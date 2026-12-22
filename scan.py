"""Resumable archive screening. Run two workers numbered 0,1."""
import chess,chess.pgn,json,sqlite3,sys,os,subprocess,re,io,zlib,functools,time
from pathlib import Path
src=sqlite3.connect('local/trainer.db')
worker=int(sys.argv[1])
variant=worker==2
db=sqlite3.connect('scan%d.db'%worker)
db.execute('create table if not exists scan(id primary key,steps integer,payload blob)')
completed={r[0] for r in db.execute('select id from scan')}
cmd=os.environ.get('FAIRY','fairy-stockfish') if variant else os.environ.get('STOCKFISH','../trainer/sf/usr/games/stockfish')
engine=subprocess.Popen([cmd],stdin=-1,stdout=-1)
def send(x):
 engine.stdin.write((x+'\n').encode());engine.stdin.flush()
send('uci\nsetoption name Hash value 64\n'+('setoption name UCI_Variant value crazyhouse\n' if variant else '')+'isready')
while not engine.stdout.readline().startswith(b'readyok'):pass
@functools.lru_cache(maxsize=90000)
def analyse(fen):
 send('position fen '+fen+'\ngo depth 4')
 res=None
 for l in engine.stdout:
  if l.startswith(b'bestmove'):
   if res:return res
   if b'(none)' in l or b'0000' in l:return (-100000 if chess.Board(fen).is_check() else 0,'',0)
   raise ValueError((l,fen))
  if b' score ' in l and b' pv ' in l and b'bound' not in l:
   kind,v=l.split(b' score ')[1].split()[:2];v=int(v)
   if kind==b'mate':v=(100000-abs(v))*(1 if v>0 else -1)
   res=(v,l.split(b' pv ')[1].decode().strip(),int(l.split()[2]))
 raise RuntimeError(fen)
start=time.monotonic()
count=0
for n,(gid,pgn,black) in enumerate(src.execute('select id,pgn,black from games order by stamp desc,id')):
 if gid in completed or (not variant and n%2!=worker) or ('[Variant "Crazyhouse"]' in pgn)!=variant:continue
 g=chess.pgn.read_game(io.StringIO(re.sub(r'\{[^}]*\}','',pgn)))
 assert not g.errors,gid
 b=g.board();moves=list(g.mainline_moves());rows=[]
 for i,m in enumerate(moves):
  if b.turn==black:b.push(m);continue
  fen=b.fen();before,pv,d=analyse(fen)
  b.push(m)
  if b.is_checkmate():after,reply=100000,''
  elif i==len(moves)-1 and b.is_game_over():after,reply=0,''
  elif pv.split()[0]==m.uci():after,reply=before,''
  else:
   v,reply,_=analyse(b.fen());after=-v
  rows.append([i,fen,m.uci(),before,after,pv,reply])
 db.execute('insert into scan values(?,?,?)',(gid,len(rows),zlib.compress(json.dumps(rows).encode(),1)))
 count+=1
 if count%25==0:db.commit()
 if count%250==0 or count==10:print(count,gid,round(time.monotonic()-start,1),analyse.cache_info(),flush=True)
db.commit();send('quit');engine.wait();print('done',count)

from position_analysis import *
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
   fen=b.fen();past=b.variation_san([]);steps=make(e,b.copy())
   if len(steps)<5:continue
   real=[b.push_san(x).uci() for x in seq[n:n+4]]
   out.append(dict(topic=t,id=id,name=title,fen=fen,past=seq[:n],real=real,played=seq[n],line=steps))
   print(len(out),id,flush=True)
(root/'theory.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))

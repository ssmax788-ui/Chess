from position_analysis import root, engine, make, chess, json
out=[]
with engine() as e:
 for i,(id,n,seq) in enumerate(json.load(open(root/'ninja_games.json'))):
  b=chess.Board()
  for word in seq[:n]:b.push_san(word)
  assert b.turn==chess.BLACK
  fen=b.fen();steps=make(e,b.copy())
  real=[b.push_san(x).uci() for x in seq[n:]]
  out.append(dict(topic=2,id=id,ninja=i,fen=fen,past=seq[:n],real=real,played=seq[n],line=steps))
  print(i,id,' '.join(x[1] for x in steps),flush=True)
 # Independent tactical exercise after the hypothetical capture of the queen.
 start=out[0]
 b=chess.Board(start["fen"])
 b.push_san("Nxe4");b.push_san("Bxd8")
 steps=make(e,b.copy())
 fen=b.fen()
 for move,_,_ in steps:b.push_uci(move)
 assert b.is_checkmate() and len(steps)==3
 out.insert(1,dict(topic=2,id=start["id"],ninja=15,fen=fen,past=start["past"]+["Nxe4","Bxd8"],real=[],played="",line=steps))
(root/'ninja.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))

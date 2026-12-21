from position_analysis import *
items=[]
counts=Counter()
with engine() as e:
 for row in db.execute("select * from games where pool='blitz' order by stamp desc"):
  g=chess.pgn.read_game(io.StringIO(row['pgn']))
  b=g.board();ms=list(g.mainline_moves())
  for i,m in enumerate(ms):
   if i>57:break
   if i<30 or i+4>len(ms) or b.turn==row['black'] or b.is_check() or b.is_capture(m) or b.gives_check(m):
    b.push(m);continue
   cp,pv=score(e,b,13)
   if abs(cp)>110:break
   a=b.parse_uci(pv.split()[0]);src=a.from_square;dst=a.to_square;kind=b.piece_type_at(src)
   if b.is_capture(a) or b.gives_check(a) or a==m:break
   file=chess.square_file(dst);rank=chess.square_rank(dst)
   if kind==chess.ROOK and chess.square_file(src)!=file and not b.pieces(chess.PAWN,b.turn)&chess.BB_FILES[file]:key='rook'
   elif kind==chess.KNIGHT and 2<=file<=5 and 2<=rank<=5:key='knight'
   elif kind==chess.PAWN and file in (2,3,4,5):key='center'
   elif kind==chess.BISHOP:key='bishop'
   elif kind==chess.PAWN:key='flank'
   elif kind==chess.QUEEN:key='queen'
   else:break
   if counts[key]>=4:break
   side=b.turn
   b.push(m);after,_=score(e,b,12);b.pop()
   loss=(after-cp) if side else cp-after
   if loss<20:break
   line=make(e,b.copy())
   if len(line)<7:break
   item=dict(topic=3,id=row['id'],name=key,past=[t for t in g.board().variation_san(ms[:i]).split() if not t.endswith('.')],fen=b.fen(),line=line,played=b.san(m),real=[v.uci() for v in ms[i:i+4]])
   items.append(item);counts[key]+=1;print(len(items),key,b.fullmove_number,b.turn,b.san(m),b.san(a),b.fen(),flush=True)
   (root/'strategy.json').write_text(json.dumps(items,ensure_ascii=False,separators=(',',':')))
   break
  if len(items)>=24:break

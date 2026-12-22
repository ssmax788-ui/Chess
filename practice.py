from position_analysis import *
import zlib,random
def rows():
 for w in (0,1):
  d=sqlite3.connect(root/('scan%d.db'%w))
  for gid,p in d.execute('select id,payload from scan order by rowid limit 2000'):
   for i,fen,played,cp,after,pv,_ in json.loads(zlib.decompress(p)):
    if i<28 or abs(cp)>170 or not 45<=cp-after<=235 or len(pv.split())<2:continue
    yield gid,i,fen,played,pv.split()[0]
def sq(n):return chess.square_name(n)
def names(bb):return ', '.join(map(sq,sorted(bb)))
def identify(b,m):
 if b.is_capture(m) or b.gives_check(m) or b.is_check():return
 own=b.turn;src,dst=m.from_square,m.to_square
 t=b.piece_type_at(src);file=chess.square_file(dst);rank=chess.square_rank(dst)
 before=b.attacks(src)-b.occupied_co[own]
 z=b.copy();z.push(m)
 attacks=z.attacks(dst)-z.occupied_co[own]
 targets=attacks&z.occupied_co[not own]
 pawns=z.pieces(chess.PAWN,not own)
 defenders=z.attackers(own,dst)
 a=sq(src);d=sq(dst)
 if t==chess.PAWN and targets-pawns:
  return 0,'Темп пешкой',f'Пешка идёт с {a} на {d} и нападает на {names(targets-pawns)}. Сопернику придётся учитывать эту угрозу. Проверьте, может ли он ответить более сильным нападением.'
 if t==chess.ROOK and chess.square_file(src)!=file and not z.pieces(chess.PAWN,own)&chess.BB_FILES[file] and len(attacks&chess.BB_FILES[file])>=4:
  typ='полуоткрытую' if pawns&chess.BB_FILES[file] else 'открытую'
  return 0,'Линия для ладьи',f'Ладья занимает {typ} линию {d[0]}. На этой вертикали ей доступны {names(attacks&chess.BB_FILES[file])}. Сравните с линией {a[0]} и посмотрите, на какой горизонтали можно вторгнуться.'
 if t==chess.KING and not b.is_castling(m) and not b.queens and chess.square_distance(dst,chess.E4)<chess.square_distance(src,chess.E4) and len(b.piece_map())<=15:
  return 0,'Активность короля',f'Ферзей уже нет. С {d} король ближе к центру, чем с {a}. Сосчитайте расстояние до ближайших пешек и проверьте, не отрежет ли соперник короля.'
 if t==chess.KNIGHT and 2<=file<=5 and 2<=rank<=5 and defenders and not z.attackers(not own,dst)&pawns:
  return 1,'Опорный пункт',f'На {d} коня поддерживают фигуры или пешки с {names(defenders)}. Сейчас вражеская пешка его не атакует. Чтобы понять, надолго ли здесь конь, проверьте соседние пешки и возможный размен.'
 if t in (chess.BISHOP,chess.KNIGHT) and len(attacks)>=len(before)+3:
  return 1,'Улучшение фигуры',f'На {a} у фигуры было {len(before)} полей под ударом без своих фигур, на {d} стало {len(attacks)}. Среди новых полей — {names(list(attacks-before)[:4])}. Это геометрия атак. Проверьте также связки и безопасность поля.'
 if t==chess.PAWN and targets&pawns and 1<=file<=6 and defenders:
  return 2,'Пешечный подрыв',f'На {d} пешка вступает в контакт с {names(targets&pawns)}. После размена поле {d} контролируется с {names(defenders)}. Рассчитайте взятие и отказ от размена. Какая линия откроется для ладьи или слона?'
 if t in [chess.QUEEN,chess.BISHOP,chess.ROOK] and len(targets)>=2:
  return 2,'Две цели',f'С {d} фигура атакует {names(targets)}. У каждой цели проверьте защитников. Даже если взять сразу нельзя, сопернику нужно координировать защиту сразу нескольких пунктов.'
def pack(e,b,pv):
 out=[]
 for u in pv.split()[:4]:
  m=b.parse_uci(u)
  out.append([u,b.san(m),{} if len(out)%2==0 else None]);b.push(m)
 return out
if __name__=='__main__':
 bins=Counter();seen=set();out=[];cand=list(rows());random.Random(2400).shuffle(cand)
 with engine() as e:
  for gid,i,fen,played,best in cand:
   if gid in seen:continue
   b=chess.Board(fen)
   if b.is_capture(b.parse_uci(played)) or b.gives_check(b.parse_uci(played)):continue
   tag=identify(b,b.parse_uci(best))
   if not tag or bins[tag[0]]>=48:continue
   cp,pv=score(e,b,14);best=pv.split()[0]
   if len(pv.split())<4 or abs(cp)>190 or best==played:continue
   tag=identify(b,b.parse_uci(best))
   if not tag or bins[tag[0]]>=48:continue
   level,title,why=tag
   actual=b.parse_uci(played);alt=b.copy();alt.push(actual)
   v,reply=score(e,alt,14)
   loss=(v-cp if b.turn else cp-v)
   if loss<28 or loss>290:continue
   raw=db.execute('select pgn from games where id=?',(gid,)).fetchone()[0]
   g=chess.pgn.read_game(io.StringIO(raw));ms=list(g.mainline_moves())
   if g.board().fen()!=chess.STARTING_FEN:continue
   past=[a for a in g.board().variation_san(ms[:i]).split() if not a.endswith('.')]
   line=pack(e,b.copy(),pv)
   line[0][2][played]=[loss,reply.split()[:3],b.san(actual),alt.variation_san([chess.Move.from_uci(x) for x in reply.split()[:3]])]
   out.append(dict(id=gid,topic=3,fen=fen,past=past,line=line,played=b.san(actual),real=[m.uci() for m in ms[i:i+4]],level=level,motif=title,why=why,loss=loss))
   seen.add(gid);bins[level]+=1
   if len(out)%10==0 or len(out)==144:print(len(out),bins,flush=True)
   if len(out)==144:break
 print(len(out),bins,flush=True)
 (root/'practice.json').write_text(json.dumps(sorted(out,key=lambda r:r['level']),ensure_ascii=False,separators=(',',':')))

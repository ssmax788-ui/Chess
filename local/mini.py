from review import *
import chess.svg,base64
db=connect()
deck=[]
for r in repeats(db):
    b=chess.Board(r['fen'])
    deck.append(dict(title=r['title'],history=history(db,r),played=r['san'],line=r['line'],best=b.parse_san(r['line'].split('...')[1].split()[0]).uci(),url=r[8].split(',')[0],pool=' / '.join(labels[x] for x in sorted(set(r[7].split(',')))),pieces={chess.square_name(s):p.symbol() for s,p in b.piece_map().items()},legal=[m.uci() for m in b.legal_moves]))
icons={s:'data:image/svg+xml;base64,'+base64.b64encode(chess.svg.piece(chess.Piece.from_symbol(s)).encode()).decode() for s in 'kqrbnpKQRBNP'}
src=Path('index.html').read_text()
draw=src[src.index('function draw()'):src.index('function running')].replace('/board/\'+p','\'+icons[p]')
html=src[:src.index('<header>')]+'''<header><strong>♞ SSMax788 · Повторение</strong><span id="score"></span></header>
<main><div id="board"></div><article><b id="tag"></b><h1 id="title"></h1><p id="history"></p>
<p>Ход чёрных. Найдите первый ход сохранённой линии Stockfish 17 на глубине 16.</p>
<small>Выберите фигуру и поле. Другие сильные ходы можно проверить в полной версии.</small>
<div id="feedback"></div><div class="bar"><button id="next">Дальше →</button><a id="link" target="_blank" rel="noopener">Партия ↗</a></div></article></main>
<script>const $=s=>document.getElementById(s),deck='''+json.dumps(deck,ensure_ascii=False)+',icons='+json.dumps(icons)+'''
let i=0,card,selected,locked,right=0,n=0
function show(){
 card=deck[i%deck.length];selected=null;locked=false
 $('tag').textContent=card.pool+' · '+(i%deck.length+1)+' из '+deck.length
 $('title').textContent=card.title;$('history').textContent=card.history
 $('feedback').textContent='';$('link').href=card.url;$('link').hidden=true
 $('score').textContent='Совпадений '+right+' из '+n
 draw()
}
function clickSquare(s){
 if(locked)return
 let m=card.legal.find(m=>m.startsWith(selected+s))
 if(!m){selected=card.legal.some(m=>m.startsWith(s))?s:null;draw();return}
 locked=true;n++;right+=Number(m===card.best)
 $('score').textContent='Совпадений '+right+' из '+n
 $('feedback').textContent=(m===card.best?'Верно! ':'Линия движка другая. ')+'В партии сыграно '+card.played+'. Рекомендация — '+card.line
 $('link').hidden=false
}
$('next').onclick=()=>{i++;show()}
'''+draw+'show()</script></html>'
Path('SSMax788.html').write_text(html)
print(len(deck))

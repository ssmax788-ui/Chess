const examples=EXAMPLES_JSON
let guide=null,detail=false,cursor=0,stops=[],pieces=[],game,playing=false,runId=0
function exitGuide(){
 runId++;playing=false;guide=null
 $('study').hidden=true;$('practice').hidden=false
}
function startGuide(deep=false){
 detail=deep
 game=examples[courseDay]
 stops=plans[courseDay]
 const rows=['RNBQKBNR','PPPPPPPP','','','','','pppppppp','rnbqkbnr']
 let p={}
 rows.forEach((row,i)=>[...row].forEach((piece,x)=>p['abcdefgh'[x]+(i+1)]=piece))
 const pos=new Chess();game.fens=[pos.fen()]
 pieces=[{...p}]
 for(let [m] of game.moves){
  pos.move(m);game.fens.push(pos.fen())
  let a=m.slice(0,2),b=m.slice(2,4),piece=p[a]
  if(piece.toLowerCase()==='p'&&a[0]!==b[0]&&!p[b])delete p[b[0]+a[1]]
  if(piece.toLowerCase()==='k'&&a[0]==='e'&&'gc'.includes(b[0])){
   let src=(b[0]==='g'?'h':'a')+a[1]
   p[(b[0]==='g'?'f':'d')+a[1]]=p[src];delete p[src]
  }
  p[b]=m[4]?(piece==='P'?m[4].toUpperCase():m[4]):piece;delete p[a]
  pieces.push({...p})
 }
 $('practice').hidden=true;$('study').hidden=false
 $('source').href='https://lichess.org/'+game.id
 $('source').textContent=game.white+' — '+game.black+' · '+game.date+' ↗'
 $('seek').max=game.moves.length
 showGuide(0)
}
function arrows(list){
 let lines=list.map((m,i)=>{
 let [x,y]=xy(m.slice(0,2)),[u,v]=xy(m.slice(2,4)),a=Math.atan2(v-y,u-x)
 return `<g transform="translate(${x} ${y}) rotate(${a*180/Math.PI})" fill="${i?'#1363bb':'#df410d'}"><path d="M12 -8 H${Math.hypot(u-x,v-y)-50} v-16 L${Math.hypot(u-x,v-y)-7} 0 l-43 24 v-16 H12Z" stroke="white" stroke-width="2"/></g>`
 }).join('')
 $('board').insertAdjacentHTML('beforeend','<svg viewBox="0 0 800 800" opacity=".9">'+lines+'</svg>')
}
function showGuide(i,ply=null){
 active=Date.now();runId++;playing=false;guide=i
 const plan=i<2,end=i===stops.length,entry=stops[i]
 const n=plan?0:end?game.moves.length:entry[0]*2-1
 cursor=ply??n
 const exact=cursor===n
 sfSet(plan?c.steps.at(-1).fen:game.fens[cursor],true)
 frame=plan?c.steps.at(-1).p:pieces[cursor]
 reply='';mark='';selected='';level=0
 if(!plan&&cursor){mark=game.moves[cursor-1][0];kind='good'}
 draw()
 $('phase').textContent=(detail?'Подробно · ':'')+c.eco
 $('caption').textContent=plan?entry[0]:end?'Всё понятно?':exact?entry[1]:'Партия по ходам'
 $('out').textContent=plan?'Схема на несколько ходов · '+(i+1)+'/2':cursor?game.moves[cursor-1][1]+(cursor%2?'. ':'… ')+game.moves[cursor-1][2]+(cursor===game.moves.length?' · 0–1':''):'Начальная позиция'
 $('note').textContent=plan?entry[1]:end?'Чёрные победили. Сможете объяснить, что они получили за пешку и куда направили фигуры?':exact?entry[2]:'Передвигайте ползунок или вернитесь к ближайшему комментарию.'
 $('extra').textContent=detail&&exact&&!end?entry[3]:''
 $('player').hidden=plan
 $('seek').value=cursor
 $('position').textContent=cursor+' / '+game.moves.length
 $('answer').hidden=!end;$('advance').hidden=end
 $('prev').disabled=!i
 $('advance').textContent=i===0?'Куда целимся →':i===1?'Смотреть партию ▶':!exact?'К комментарию →':i===stops.length-1?'Показать финал ▶':'Дальше ▶'
 $('play').textContent='▶'
 if(plan)arrows(entry[2].split(' '))
 else if(!end&&exact){
  let m=game.moves[n]
  arrows([m[0]])
  $('out').textContent='Идея чёрных · '+m[1]+'… '+m[2]
 }
}
function seek(p){
 p=Math.max(0,Math.min(p,game.moves.length))
 let i=stops.findIndex((v,k)=>k>=2&&v[0]*2-1>=p)
 if(i<0)i=p===game.moves.length?stops.length:stops.length-1
 showGuide(i,p)
}
async function advance(){
 if(playing){seek(cursor);return}
 if(guide===0)return showGuide(1)
 if(guide===1)showGuide(2,0)
 let target=stops.findIndex((v,k)=>k>=2&&v[0]*2-1>cursor)
 if(target<0)target=stops.length
 let limit=target===stops.length?game.moves.length:stops[target][0]*2-1
 const id=++runId
 sfSet(null);playing=true;$('play').textContent='Ⅱ';$('advance').textContent='Пауза'
 $('caption').textContent='Смотрите за чёрными'
 $('note').textContent='Остановимся в ключевой позиции.';$('extra').textContent=''
 while(cursor<limit){
  const [m,num,san]=game.moves[cursor]
  let a=m.slice(0,2),b=m.slice(2,4),[x,y]=xy(a),[u,v]=xy(b)
  mark=m;kind='good';draw()
  $('out').textContent=num+(cursor%2?'… ':'. ')+san
  let img=$(a).querySelector('img');$(a).style.zIndex=3
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)img.animate([{transform:'none'},{transform:'translate('+(u-x)+'%,'+(v-y)+'%)'}],{duration:230,fill:'forwards'})
  await pause(235)
  if(id!==runId)return
  frame=pieces[++cursor];draw();$('seek').value=cursor;$('position').textContent=cursor+' / '+game.moves.length
  await pause(detail?510:170)
  if(id!==runId)return
 }
 showGuide(target)
}
$('advance').onclick=advance
$('play').onclick=()=>cursor===game.moves.length?showGuide(2,0):advance()
$('prev').onclick=()=>showGuide(guide-1)
$('seek').oninput=e=>seek(+e.target.value)
$('backOne').onclick=()=>seek(cursor-1)
$('one').onclick=()=>seek(cursor+1)
$('deeper').onclick=()=>startGuide(true)
$('understood').onclick=()=>{today()['clear'+courseDay]=true;save();schedule();nextTheory()}
$('train').onclick=()=>lesson(courseDay)

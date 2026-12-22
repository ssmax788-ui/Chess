const pools={bullet:'Пуля',blitz:'Блиц',other:'Другой темп',setup:'Из позиции',crazyhouse:'Crazyhouse'}
const fmt=n=>n.toLocaleString('ru-RU')
let archiveIndex=null,filtered=[],archiveN=0,requestNo=0,shardKey=-1,shardData,archiveItem,reviewWorker
const archiveFiles='mistakes/'
const archiveLabels=['','Небольшое изменение','Ошибка','Грубая ошибка']
function abortCheck(){
 requestNo++;reviewWorker?.terminate();reviewWorker=null
}
function showArchive(){
 abortCheck();desk('archive');won=true;selected='';mark='';reply='';level=0
 $('archive').hidden=false;$('practice').hidden=true;$('archiveCard').hidden=false
 $('desk').querySelector('main').hidden=true
 $('legacy').onclick=personal
 $('matchCount').textContent='Загружаю список партий…'
 if(archiveIndex)filterArchive()
 else fetch(archiveFiles+'index.json').then(r=>r.json()).then(data=>{
  archiveIndex=data;if(mode==='archive')filterArchive()
 }).catch(()=>{$('matchCount').textContent='Не удалось загрузить список. Откройте раздел ещё раз при подключении к сети.'})
}
function filterArchive(){
 if(!archiveIndex||mode!=='archive')return
 abortCheck()
 const color=$('errorColor').value,pool=$('errorPool').value,threshold=+$('severity').value
 const term=$('errorId').value.trim().toLowerCase().split(/[?#]/)[0].replace(/\/$/,'').split('/').pop()
 filtered=[]
 let count=0
 for(const g of archiveIndex){
  if(color!==''&&+color!==g[2]||pool&&g[3]!==pool||term&&!g[0].toLowerCase().includes(term))continue
  let indices=[]
  for(let j=0;j<g[5].length;j++)if(+g[5][j]>=threshold)indices.push(j)
  if(indices.length){filtered.push([count,g,indices]);count+=indices.length}
 }
 $('matchCount').textContent=fmt(count)+' позиций · партий '+fmt(filtered.length)
 $('jump').max=count;$('paging').hidden=!count
 $('desk').querySelector('main').hidden=!count
 if(count)loadArchive(0)
 else sfSet(null)
}
async function loadArchive(i){
 abortCheck()
 const token=requestNo
 archiveN=Math.max(0,Math.min(+$( 'jump').max-1,Math.floor(i)||0))
 $('jump').value=archiveN+1
 $('prior').disabled=!archiveN;$('later').disabled=archiveN+1===+$('jump').max
 $('desk').querySelector('main').hidden=true
 $('loadState').textContent='Загрузка…'
 const [base,g,indices]=filtered.findLast(row=>row[0]<=archiveN)
 const [id,date,black,pool,file]=g
 try{
 if(shardKey!==file){
  const part=await fetch(archiveFiles+String(file).padStart(3,'0')+'.json').then(r=>r.json())
  if(requestNo!==token)return
  shardKey=file;shardData=part
 }
 const [opening,list]=shardData[id]
 const [ply,fen,before,after,pv,replyPV,actual,grade]=list[indices[archiveN-base]]
 whiteSide=!black;won=true;level=0;selected='';mark='';reply=''
 const crazy=pool==='crazyhouse'
 const standardFen=fen.replace(/\[.*?\]|~/g,'')
 const board=new Chess(standardFen,{skipValidation:true})
 frame=boardMap(board)
 const played=actual.split(' ')[0]
 archiveItem={token,played,fen,actual,pv,replyPV,before,after,crazy,grade,id,ply,verified:false}
 $('errorSource').href='https://lichess.org/'+id+(black?'/black':'')+'#'+ply
 $('errorSource').textContent=id+' · '+date+' ↗'
 $('errorName').textContent=pools[pool]+' · '+opening
 $('color').textContent=whiteSide?'Вы за белых':'Вы за чёрных'
 $('board').setAttribute('aria-label',$('color').textContent)
 $('out').textContent='Ход '+(Math.floor(ply/2)+1)+(black?'… чёрных':'. белых')
 $('caseText').textContent=crazy?'Вариант с пополнением резерва. Фигуры в запасе — '+(fen.match(/\[(.*?)\]/)?.[1]||'нет')+'. Символ @ обозначает выставление фигуры.':'Что вы изменили бы в этой позиции? Сделайте ход или откройте разбор.'
 $('caseLine').textContent='';$('verification').textContent=crazy?'Fairy-Stockfish · глубина 4':'Сверяю со Stockfish Lite…'
 $('caseTag').textContent=archiveLabels[grade]+' · предварительно'
 $('caseReveal').textContent='Показать разбор'
 $('caseActual').hidden=crazy;$('caseBest').hidden=crazy
 $('caseActual').disabled=false;$('caseBest').disabled=false
 $('loadState').textContent='';$('desk').querySelector('main').hidden=false
 sfSet(crazy?null:fen);draw()
 if(!crazy)verifyFlag(archiveItem)
 }catch(e){if(token===requestNo)$('loadState').textContent='Не удалось открыть позицию. Проверьте соединение и нажмите «Перейти».';console.error(e)}
}
function scoreText(n){return Math.abs(n)>90000?(n<0?'−':'+')+'M'+(100000-Math.abs(n)):(n>0?'+':'')+(n/100).toFixed(2).replace('.',',')}
function notation(fen,seq){
 if(!seq)return '—'
 let b=new Chess(fen)
 return seq.split(' ').map(m=>b.move(m).san).join(' ')
}
function consequence(a){
 if(a.crazy)return ''
 if(a.verified&&a.before-a.after<50)return ' На большей глубине существенной потери нет. Перейдите к следующей позиции.'
 if(!a.replyPV)return ''
 const b=new Chess(a.fen)
 b.move(a.played)
 const reply=b.move(a.replyPV.split(' ')[0])
 const piece={p:'пешку',n:'коня',b:'слона',r:'ладью',q:'ферзя'}
 const effect=b.isCheckmate()?'ставит мат':reply.captured?'забирает '+piece[reply.captured]+' на '+reply.to+(b.isCheck()?' с шахом':''):b.isCheck()?'объявляет шах':'играет '+reply.san
 return ' В расчёте движка соперник '+effect+'. '+(a.actual.split(' ')[1]===reply.lan?'Так было и в партии.':'Сравните этот ответ с партией.')
}
function revealFlag(){
 const a=archiveItem
 if(!a||requestNo!==a.token)return
 a.revealed=true
 const san=seq=>a.crazy?seq:notation(a.fen,seq)
 $('caseText').textContent='В партии '+san(a.played)+'. Оценка с вашей стороны '+scoreText(a.before)+' → '+scoreText(a.after)+'.'+consequence(a)
 $('caseLine').textContent='Вариант движка · '+san(a.pv)+'\nВ партии · '+san(a.actual)+(a.replyPV?'\nОтвет на ваш ход · '+san(a.played+' '+a.replyPV):'')
 frame=boardMap(new Chess(a.fen.replace(/\[.*?\]|~/g,''),{skipValidation:true}))
 selected='';mark=a.played;kind=a.verified&&a.before-a.after<50?'other':'bad';draw()
 if(!a.pv.split(' ')[0].includes('@'))arrows([a.pv.split(' ')[0]])
 $('caseReveal').textContent='Исходная позиция и разбор'
}
function tryArchive(square){
 let a=archiveItem
 if(!a||a.token!==requestNo||a.crazy||a.animating)return
 const b=new Chess(a.fen)
 if(a.revealed&&!selected){sfSet(a.fen,true);frame=boardMap(b);mark='';draw()}
 const piece=b.get(square)
 if(piece?.color===b.turn()){selected=square;mark=square;kind='good';draw();selected=square;return}
 if(!selected)return
 const u=selected+square;selected=''
 const move=b.moves({verbose:true}).find(m=>m.lan.startsWith(u))
 if(!move){mark='';draw();$('caseText').textContent='Выберите допустимый ход.';return}
 a.attempt=b.moves({verbose:true}).find(m=>m.lan===u+'q')?.lan||move.lan;revealFlag();showAttempt(a)
}
function showAttempt(a){
 const m=a.attempt
 if(!m)return
 $('caseText').textContent=(a.pv.startsWith(m)?'Совпадает с выбором движка. ':m===a.played?'Вы повторили ход из партии. ':'Вы выбрали другой вариант. ')+$('caseText').textContent
}
async function replayFlag(real){
 const a=archiveItem
 if(!a||a.crazy||a.animating||a.token!==requestNo)return
 revealFlag()
 a.animating=true
 const b=new Chess(a.fen)
 sfSet(null)
 for(const m of (real?a.actual:a.pv).split(' ').slice(0,6)){
  if(requestNo!==a.token)return
  mark=m;kind=real?'other':'good';b.move(m);frame=boardMap(b);draw()
  await pause(620)
 }
 if(requestNo!==a.token)return
 a.animating=false;sfSet(b.fen(),true)
 if(a.pending){a.pending=false;sfSet(a.fen,true);revealFlag();showAttempt(a)}
}
function verifyFlag(a){
 const key='sfcheck14-'+a.id+'-'+a.ply
 function apply(v){
  if(a.token!==requestNo)return
  Object.assign(a,v,{verified:true})
  const loss=a.before-a.after
  $('caseTag').textContent=loss<50?'Ошибка не подтвердилась':'Потеря подтверждена'
  $('verification').textContent='Stockfish Lite · глубина '+v.depth+' · '+(loss<50?'потеря меньше 0,50':'открыть оценку можно в разборе')
  if(a.animating)a.pending=true
  else if(a.revealed&&!selected){sfSet(a.fen,true);revealFlag();showAttempt(a)}
 }
 try{const data=localStorage.getItem(key);if(data){apply(JSON.parse(data));return}}catch{}
 let job
 try{job=reviewWorker=new Worker('engine/stockfish-17.1-lite-single-03e3232.js')}catch{$('verification').textContent='Доступен только обзор на глубине 4';return}
 const b=new Chess(a.fen);b.move(a.played)
 const results=[]
 let last=null
 const send=s=>job.postMessage(s)
 const analyse=f=>{last=null;send('position fen '+f);send('go depth 14 movetime 2800')}
 const fail=()=>{job.terminate();if(a.token===requestNo)$('verification').textContent='Уточнение недоступно · глубина 4'}
 job.onerror=fail
 job.onmessage=e=>{
  if(requestNo!==a.token)return
  const l=String(e.data)
  if(l==='uciok')analyse(a.fen)
  const m=l.match(/^info depth (\d+).*? score (mate|cp) (-?\d+) .*? pv (.+)/)
  if(m&&!/bound/.test(l))last={depth:+m[1],cp:m[2]==='cp'?+m[3]:Math.sign(+m[3])*(100000-Math.abs(+m[3])),pv:m[4].trim().split(' ').slice(0,6).join(' ')}
  if(!l.startsWith('bestmove'))return
  if(!last||last.depth<6)return fail()
  results.push(last)
  if(results.length===1&&!b.isGameOver()&&!last.pv.startsWith(a.played)){analyse(b.fen());return}
  job.terminate()
  const [x,y]=results
  const data={before:x.cp,after:y?-y.cp:b.isGameOver()?(b.isCheckmate()?100000:0):x.cp,pv:x.pv,replyPV:y?.pv||'',depth:Math.min(x.depth,y?.depth??x.depth)}
  try{localStorage.setItem(key,JSON.stringify(data))}catch{}
  apply(data)
 }
 send('uci')
}
for(let id of ['severity','errorPool','errorColor','errorId'])$(id).onchange=filterArchive
$('jumpTo').onclick=()=>loadArchive(+$('jump').value-1)
$('prior').onclick=()=>loadArchive(archiveN-1)
$('later').onclick=()=>loadArchive(archiveN+1)
$('caseActual').onclick=()=>replayFlag(true)
$('caseBest').onclick=()=>replayFlag(false)
$('caseReveal').onclick=()=>{if(!archiveItem.animating){sfSet(archiveItem.crazy?null:archiveItem.fen,true);revealFlag()}}
$('personal').onclick=showArchive

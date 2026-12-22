const topics=['Французская защита','Отказанный ферзевый гамбит','Гамбиты','Позиционная игра'],library=[0,1,2].map(n=>bank.filter(x=>x.topic===n)).concat([strategyBank])
let topic=0,mode='menu',whiteSide=false,current=null,pending=false,lessonIndex=0,returnTopic=0
state.offset??=[0,0,0];state.seen??=[]
function menu(){
 if(busy)return
 abortCheck();sfSet(null);exitGuide();mode='menu';whiteSide=false
 dashboard();$('welcome').hidden=false;$('desk').hidden=true
 if(state.fetched===day())refreshPuzzles()
 $('dailyStatus').textContent='Уровень задач · '+(state.rating||2171)+' · средний диапазон ±100'
}
function desk(m){
 abortCheck();$('archive').hidden=true;$('archiveCard').hidden=true;$('desk').querySelector('main').hidden=false
 $('moduleBar').hidden=true;sources(null);mode=m;whiteSide=false;exitGuide()
 $('welcome').hidden=true;$('desk').hidden=false
 $('plan').hidden=m!=='classic'&&!(m==='theory'&&topic===2)
 $('finish').hidden=m!=='classic'&&m!=='theory'
 $('more').hidden=true;$('analysis').hidden=true;$('color').textContent='Вы за чёрных'
 $('again').hidden=false;$('skip').hidden=false;$('reviewNow').hidden=true
 $('skip').textContent=m==='puzzle'?'Пропустить':'Другой вариант →'
 $('pool').hidden=m!=='mistakes'
 $('catalog').hidden=m!=='classic'&&m!=='theory'
 $('catalog').replaceChildren()
 $('catalog').onchange=()=>openTopic(topic,+$('catalog').value)
}
function label(t,x){
 if(t===3)return unitName(x)
 if(x.ninja!==undefined)return groupName(x)+' · '+ninjaTopics[x.ninja][0].split(' · ').at(-1)
 if(t===2)return cards[first+x.name].eco
 return themes[t][[...new Set(library[t].map(v=>v.name))].indexOf(x.name)][0]
}
function syllabus(t){
 if(t!==2)return library[t]
 let arr=[...ninjaBank]
 for(let i=0;i<7;i++)arr.push(i,...library[2].filter(x=>x.name===i))
 return arr
}
function openTopic(t,index=t===2?(state.ninjaOffset??0):state.offset[t]){
 if(busy)return
 topic=t;returnTopic=(t+1)%4
 let list=syllabus(t)
 lessonIndex=index%list.length;if(t===2)state.ninjaOffset=lessonIndex;else state.offset[t]=lessonIndex;save()
 let x=list[lessonIndex]
 if(typeof x==='number')lesson(x)
 else{
 desk('theory');current=x;whiteSide=x.fen.split(" ")[1]==="w"
 sources(x)
 let theme=t===3?unit(x):x.ninja!==undefined?[label(t,x),...ninjaTopics[x.ninja].slice(1)]:t===2?[label(t,x),cards[first+x.name].idea,plans[x.name][1][1]+' '+plans[x.name][1][3]]:themes[t][[...new Set(library[t].map(v=>v.name))].indexOf(x.name)]
 const b=new Chess(x.fen)
 c={steps:buildSteps(b,x.line),eco:theme[0],hist:x.past.join(' '),url:x.book?'https://www.gutenberg.org/ebooks/33870':'https://lichess.org/'+x.id,idea:theme[1],more:theme[2],played:x.played,real:x.real}
 courseDay=null;helped=false;step(0)
 }
 $('catalog').replaceChildren(...list.map((v,i)=>new Option((i+1)+'. '+(typeof v==='number'?cards[first+v].eco+' · основы':label(t,v)+' · ход '+(Math.floor(v.past.length/2)+1)),i)))
 $('catalog').value=lessonIndex;workbookUI()
}
function nextTheory(){openTopic(topic,lessonIndex+1)}
function boardMap(b){return Object.fromEntries(b.board().flat().filter(Boolean).map(p=>[p.square,p.color==='b'?p.type:p.type.toUpperCase()]))}
function buildSteps(b,line){
 let steps=[]
 for(let [best,_,alts] of line){
  let fen=b.fen(),p=boardMap(b),legal=b.moves({verbose:true}).map(m=>m.lan)
  let m=b.move(best),targets=b.board().flat().filter(v=>v&&v.color!==m.color&&v.type!=='p'&&b.attackers(v.square,m.color).includes(m.to))
  const center=['e4','d4','e5','d5'].filter(sq=>b.attackers(sq,m.color).includes(m.to))
  let why=(m.isKingsideCastle()||m.isQueensideCastle())?'Рокировка уводит короля из центра и выводит ладью.':(m.captured?'Взятие на '+m.to+' ('+names[m.captured]+'). ':'')+(b.isCheckmate()?'Мат. ':b.isCheck()?'Шах. ':targets.length?'Под ударом '+targets.map(v=>names[v.type]+' '+v.square).join(', ')+'. ':center.length?'Контроль центра — '+center.join(', ')+'. ':m.from[1]===(m.color==='w'?'1':'8')?'Фигура выходит с начальной горизонтали. ':'Фигура переходит на '+m.to+'.')
  steps.push({fen,p,legal,best,alts,san:m.san,why})
 }
 steps.push({fen:b.fen(),p:boardMap(b)})
 return steps
}
function reviewTheory(i=0,deep=false){
 if(busy)return
 won=true;selected='';level=0;reply='';mark=''
 $('practice').hidden=true;$('analysis').hidden=false
 let t=c.steps[i],w=c.steps[i+1]
 frame=t.p;sfSet(t.fen,true);draw();arrows([t.best])
 $('reviewTitle').textContent=c.eco+' · '+(i/2+1)+' из '+Math.floor(c.steps.length/2)
 $('out').textContent=(whiteSide?'План белых · ':'План чёрных · ')+t.san
 $('why').textContent=(i||!c.played?'':('В партии '+c.played+'. '))+(current.book?'Капабланка сыграл ':'Stockfish предлагает ')+t.san+'. '+t.why+(w.best?(whiteSide?' Ответ чёрных — ':' Ответ белых — ')+w.san+'. '+w.why:'')
 const positionalMode=topic===3
 $('deep').textContent=deep?(positionalMode?'Вернитесь к своему плану. Что изменится после лучшего ответа соперника?':c.more)+' Проследите ход '+t.best.slice(0,2)+' → '+t.best.slice(2,4)+'. Сравните, какие поля фигура контролирует до и после хода.':''
 $('savedNote').textContent=positionalMode&&state.notes[current.id]?'Ваш план · '+state.notes[current.id]:''
 $('goal').textContent=positionalMode?(current.motif?current.motif+'. ':'')+c.more:c.idea
 $('comparison').textContent=''
 if(positionalMode&&current.loss){
  const firstStep=c.steps[0]
  const alt=firstStep.alts[current.real[0]]
  $('comparison').textContent='В партии '+current.played+'. Возможный ответ движка — '+alt[3]+'. В учебной линии оценка после первого хода лучше примерно на '+(current.loss/100).toFixed(2).replace('.',',')+' пешки (глубина 14).'
 }
 $('previous').disabled=i===0
 $('previous').onclick=()=>reviewTheory(i-2,deep)
 let end=!c.steps[i+2]?.best
 $('continue').textContent=end?'Да, всё понял · новый вариант →':'Следующая идея →'
 $('continue').onclick=()=>end?nextTheory():reviewTheory(i+2,deep)
 $('question').hidden=!end
 $('explain').onclick=()=>reviewTheory(0,true)
 $('repeatLine').onclick=()=>openTopic(topic,lessonIndex)
 $('record').href=c.url;$('record').textContent=current.book?'Капабланка · §24, пример 54 ↗':current.ninja===15?'Исходная партия до развилки ↗':'Партия ↗'
}
function taskFromAPI({game,puzzle}){
 let b=new Chess()
 for(let san of game.pgn.split(' '))b.move(san)
 let fen=b.fen(),last=b.history({verbose:true}).at(-1).lan
 for(let m of puzzle.solution)b.move(m)
 return [puzzle.id,puzzle.rating,fen,puzzle.solution,last]
}
async function refreshPuzzles(){
 if(pending||state.fetched===day()||Date.now()<(state.retry||0))return
 pending=true
 try{
  const get=async path=>{
   const r=await fetch('https://lichess.org/api/'+path,{signal:AbortSignal.timeout(12000)})
   if(!r.ok)throw Error(r.status)
   return r.json()
  }
  let profile=await get('user/SSMax788')
  state.rating=profile.perfs.puzzle.rating;state.blitz=profile.perfs.blitz?.rating;state.bullet=profile.perfs.bullet?.rating
  let a=await get('puzzle/batch/mix?nb=50&difficulty='+(state.rating>1900?'hardest':state.rating>1650?'harder':'normal'))
  const fresh=[]
  for(let item of a.puzzles){
   if(Math.abs(item.puzzle.rating-state.rating)>100||item.puzzle.solution.some(m=>m.length>4&&m[4]!=='q'))continue
   try{fresh.push(taskFromAPI(item))}catch{}
  }
  state.fresh=fresh;state.fetched=day()
 }catch{state.retry=Date.now()+600000}
 finally{
  pending=false;save();ratingBar()
  $('dailyStatus').textContent='Задачи · '+(state.rating||2171)+' ±100 · '+(state.fetched===day()&&state.fresh?.length?'обновлено сегодня':'резерв Lichess')
 }
}
function puzzle(){
 if(busy)return
 refreshPuzzles()
 const target=state.rating||2171
 const daily=state.fetched===day()?state.fresh||[]:[]
 let pool=reserve.filter(x=>Math.abs(x[1]-target)<=100)
 if(!pool.length)pool=reserve.slice().sort((a,b)=>Math.abs(a[1]-target)-Math.abs(b[1]-target)).slice(0,100)
 const rot=Math.floor((Date.now()-new Date().getTimezoneOffset()*60000)/86400000)*31%pool.length
 const list=[...daily,...pool.slice(rot),...pool.slice(0,rot)]
 let task=list.find(x=>!state.seen.includes(x[0]))
 if(!task){state.seen=[];task=list[0]}
 const [id,rating,fen,solution,last]=task
 const b=new Chess(fen)
 desk('puzzle');whiteSide=b.turn()==='w';courseDay=null;helped=false
 c={eco:'Задача Lichess · '+rating,steps:buildSteps(b,solution.map(m=>[m])),hist:'Последний ход '+last,idea:'Решение найдено',url:'https://lichess.org/training/'+id,id,last}
 state.seen.push(id);save();step(0)
}
function askPuzzle(solved){
 if(!solved)sfSet(s.fen,true)
 won=true;$('more').hidden=false;$('hint').hidden=true;$('go').hidden=true;$('again').hidden=true;$('skip').hidden=true
 $('title').textContent='Ещё задача?'
 $('msg').textContent=solved?'Верно! '+c.steps.filter(x=>x.best).map(x=>x.san).join(' · '):'Задача пропущена. Можно вернуться к ней на Lichess.'
 $('noMore').textContent='Нет · '+topics[returnTopic]+' →'
 $('solutionLink').href=c.url
}
function configure(){
 coach()
 $('color').textContent=whiteSide?'Вы за белых':'Вы за чёрных'
 $('board').setAttribute('aria-label',whiteSide?'Доска со стороны белых':'Доска со стороны чёрных')
 $('link').textContent=mode==='theory'&&current?.book?'Открыть книгу ↗':current?.ninja===15&&mode==='theory'?'Исходная партия до развилки ↗':'Открыть на Lichess ↗'
 $('origin').hidden=mode!=='theory'||j!==0
 $('analysis').hidden=true;$('more').hidden=true
 if(mode==='theory'){
  $('tag').textContent=(current.book?'Гастингс · 1919':current.ninja===15?'Учебная ветка':current.ninja!==undefined?'Debut Ninja · практика':topic===2?'Партия-пример':whiteSide?'SSMax788 · белые':'SSMax788 · чёрные')+' · '+(lessonIndex+1)+' / '+syllabus(topic).length
  $('title').textContent=c.eco
  $('msg').textContent=(topic===3?'': 'Идея варианта. ')+c.idea+(whiteSide?' Найдите ход за белых.':' Найдите ход за чёрных.')
  $('reviewNow').hidden=false;$('reviewNow').textContent='Разобрать план и ходы →'
 }else if(mode==='puzzle'){
  $('color').textContent=whiteSide?'Вы за белых':'Вы за чёрных'
  $('tag').textContent=c.eco+' · '+(state.fresh?.some(x=>x[0]===c.id)?'API':'резерв')
  $('title').textContent=whiteSide?'Ход белых':'Ход чёрных'
  $('out').textContent='Последний ход · '+(j?c.steps[j-1].san:c.last)
  $('msg').textContent='Найдите сильнейшее продолжение. Ответ соперника появится автоматически.'
  if(!j){mark=c.last;kind='good'}
 }else $('reviewNow').textContent='План и пример партии →'
}
$('finish').onclick=puzzle
$('home').onclick=menu
$('yesMore').onclick=puzzle
$('noMore').onclick=()=>openTopic(returnTopic)
$('startPuzzle').onclick=()=>{returnTopic=0;puzzle()}
$('personal').onclick=personal
$('daily').onclick=()=>openTopic(2,ninjaWeek[weekday])
async function origin(){
 if(busy)return
 lock(true);level=0;selected='';mark='';reply=''
 const b=new Chess()
 frame=boardMap(b);draw()
 $('msg').textContent='Следите за борьбой за центр. После последнего хода соперника попробуйте сыграть сами.'
 for(let san of current.past){
  let side=b.turn(),n=b.moveNumber(),m=b.move(san)
  $('out').textContent=n+(side==='w'?'. ':'… ')+san
  mark='';reply=''
  await slide(m.lan,side==='w'?'reply':'good')
  frame=boardMap(b);draw();await pause(170)
 }
 lock(false);step(0)
}
$('origin').onclick=origin

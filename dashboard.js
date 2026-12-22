state.completed??={}
state.notes??={}
state.offset[3]??=0
let dashboardDate=''
const gambitNames=['Гамбит Стаффорда','Гамбит Энглунда','Контргамбит Альбина','Венский гамбит за чёрных']
$("daily").textContent="Сегодня · "+label(2,ninjaBank[ninjaWeek[weekday]])
function groupName(x){
 if(x.ninja!==undefined)return gambitNames[x.ninja===15||x.ninja<6?0:x.ninja<9?1:x.ninja<12?2:3]
 return cards[first+(typeof x==='number'?x:x.name)].eco
}
function uid(x){
 if(typeof x==='number')return 'base'+x
 return x.id+'-'+x.past.length
}
function complete(){
 const x=mode==='mistakes'?'error'+cards.indexOf(c):mode==='puzzle'?'task'+c.id:uid(syllabus(topic)[lessonIndex])
 const prev=state.completed[x]
 state.completed[x]={day:day(),solo:!!prev?.solo||!helped}
 if(mode==='puzzle')today().puzzles=(today().puzzles||0)+1
}
function meter(percent,below){
 const color=percent>=75?'#168552':percent>=35?'#edb421':'#d95348'
 return '<span class="track"><span style="background:'+color+';width:'+percent+'%"></span></span><span class="caption">'+below+'</span>'
}
function progress(items){
 const count=items.filter(k=>state.completed[k]).length,pct=Math.floor(100*count/items.length)
 return meter(pct,count+' из '+items.length+' · '+pct+'%')
}
function ratingBar(){
 const r=state.rating||2171,lo=Math.floor(r/100)*100
 $('startPuzzle').innerHTML='Задачи Lichess <b>'+r+'</b>'+meter(r-lo,'<span>'+lo+'</span><span>'+(r-lo)+' / 100</span><span>'+(lo+100)+'</span>')
 $('ratings').textContent='Блиц '+(state.blitz||1983)+'   ·   Пуля '+(state.bullet||2069)
}
function resume(t,indices){
 let idx=indices.find(i=>!state.completed[uid(syllabus(t)[i])])
 if(idx===undefined)idx=indices.find(i=>!state.completed[uid(syllabus(t)[i])]?.solo)??indices[0]
 openTopic(t,idx)
}
function dashboard(){
 dashboardDate=day()
 const date=new Date(),d=Math.floor(Date.UTC(date.getFullYear(),date.getMonth(),date.getDate())/86400000)
 const repeat=syllabus(3).findIndex(v=>{
  const r=state.completed[uid(v)]
  return r&&!r.solo&&r.day!==day()
 })
 const route=repeat>=0?3:[3,0,1,2,3,1,0][d%7]
 $('dateLabel').textContent=date.toLocaleDateString('ru-RU',{weekday:'long',day:'numeric',month:'long'})
 const items=syllabus(route),idx=repeat>=0?repeat:(d*5+Math.floor(d/7))%items.length
 const featured=items[idx]
 $('route').textContent=(repeat>=0?'Повторить · ':'Начать · ')+(route===2?groupName(featured):label(route,featured))+' →'
 $('route').onclick=()=>openTopic(route,idx)
 $('dailyPlan').textContent=['10 мин · '+topics[route],d%2?'10 мин · свои ошибки':'10 мин · задачи',d%2?'10 мин · задачи':'10 мин · свои ошибки'].join('   /   ')
 ratingBar()
 const boxes=$('topicButtons')
 boxes.replaceChildren()
 for(let t of [1,2,0,3]){
  const list=syllabus(t),button=document.createElement('button')
  button.innerHTML=topics[t]+'<small>'+(t===3?'Миттельшпиль · обе стороны':t===1?'За белых':t===2?'За чёрных · выбрать гамбит ▾':'За чёрных')+'</small>'+progress(list.map(uid))
  button.onclick=()=>{if(t===2){$('gamList').hidden=!$('gamList').hidden;button.setAttribute('aria-expanded',!$('gamList').hidden);if(!$('gamList').hidden)$('gamList').scrollIntoView({block:'nearest'})}else resume(t,list.map((_,i)=>i))}
  if(t===2){button.innerHTML=button.innerHTML.replace('выбрать гамбит ▾','10 названий ниже');button.onclick=()=>{$('gamList').scrollIntoView({block:'start',behavior:'smooth'})}}
  if(t===2)button.setAttribute('aria-expanded',!$('gamList').hidden)
  boxes.append(button)
 }
 $('gamList').replaceChildren()
 const g=syllabus(2)
 for(let name of new Set(g.map(groupName))){
  const ids=g.map((_,i)=>i).filter(i=>groupName(g[i])===name)
  const btn=document.createElement('button')
  btn.innerHTML=name+progress(ids.map(i=>uid(g[i])))
  btn.onclick=()=>resume(2,ids)
  $('gamList').append(btn)
 }
 $('personal').innerHTML='Разбор моих ошибок<small>'+fmt(coverage.games)+' партий · оба цвета</small><small>'+fmt(coverage.flagged)+' отметок · глубина 4</small>'
 $('coverage').textContent=fmt(coverage.moves)+' ходов в '+fmt(coverage.games)+' партиях. Из них '+fmt(coverage.byPool.crazyhouse)+' партий в Crazyhouse.'
 $('taskCount').textContent='Сегодня решено задач в тренажёре — '+(today().puzzles||0)+'. Учитываем прохождение каждого урока один раз, в том числе с подсказкой.'
}
function coach(){
 const enabled=mode==='theory'&&topic===3
 $('coach').hidden=!enabled
 if(!enabled)return
 $('thinking').hidden=j>0
 $('intent').value=state.notes[current.id]||''
 $('focus').textContent=j?c.more:'1. Что хочет соперник?  2. Где слабость в пешечной структуре?  3. Какую фигуру можно улучшить?'
}
$('intent').oninput=()=>{state.notes[current.id]=$('intent').value;save()}

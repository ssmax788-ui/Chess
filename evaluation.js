// One search at a time. Only publish pairs from a single completed depth.
const sfCache=new Map()
let sfWorker,sfReady=false,sfJob=null,sfFen='',sfShown=false,sfResult=null,sfTimer
function sfControls(){
 const wait=Math.max(0,Math.ceil(state.delay-(Date.now()-start)/1000))
 const button=$('sfShow')
 button.hidden=sfShown||!sfFen||!sfResult?.lines.length
 button.disabled=wait>0||busy
 button.textContent='Показать ходы'+(wait?' · '+wait+' с':'')
}
function sfPaint(result){
 sfResult=result
 $('sfScore').textContent=result?.score||'…'
 $('sfDepth').textContent=result?.depth?' · глубина '+result.depth:''
 $('sfLines').replaceChildren()
 if(sfShown&&result)for(let [san,value] of result.lines){
  let cell=document.createElement('span')
  cell.textContent=san+'  '+value
  $('sfLines').append(cell)
 }
 sfControls()
}
$('sfShow').onclick=()=>{
 if(busy||Date.now()-start<state.delay*1000)return
 sfShown=true;helped=true;sfPaint(sfResult)
}
function sfFail(){
 clearTimeout(sfTimer)
 sfWorker?.terminate();sfWorker=null;sfJob=null;sfReady=false
 if(sfFen&&!sfCache.has(sfFen))sfPaint({score:'Нет связи с движком',lines:[]})
}
function sfRun(){
 if(!sfFen||sfCache.has(sfFen)||sfJob)return
 if(!sfWorker){
  try{
   sfWorker=new Worker('engine/stockfish-17.1-lite-single-03e3232.js')
   sfWorker.onmessage=e=>sfMessage(String(e.data))
   sfWorker.onerror=sfFail
   sfWorker.postMessage('uci')
   sfTimer=setTimeout(sfFail,30000)
  }catch{sfFail()}
  return
 }
 if(!sfReady)return
 const board=new Chess(sfFen)
 sfJob={fen:sfFen,board,only:board.moves().length===1,pairs:new Map()}
 sfWorker.postMessage('position fen '+sfFen)
 sfWorker.postMessage('go depth 14 movetime 1800')
 sfTimer=setTimeout(sfFail,12000)
}
function sfMessage(line){
 if(line==='uciok'){
  sfWorker.postMessage('setoption name MultiPV value 2')
  sfWorker.postMessage('isready')
 }else if(line==='readyok'){
  clearTimeout(sfTimer);sfReady=true;sfRun()
 }else if(sfJob&&line.startsWith('bestmove')){
  clearTimeout(sfTimer)
  if(sfJob.result&&!sfJob.stopped){
   sfCache.set(sfJob.fen,sfJob.result)
   if(sfCache.size>400)sfCache.delete(sfCache.keys().next().value)
  }
  if(sfJob.fen===sfFen&&!sfJob.result&&!sfJob.stopped){
   sfJob=null;sfPaint({score:'Нет оценки',lines:[]});return
  }
  sfJob=null;sfRun()
 }else if(sfJob&&sfJob.fen===sfFen&&!sfJob.stopped){
  const m=line.match(/^info depth (\d+) .*?multipv ([12]) score (cp|mate) (-?\d+) .*?pv ([a-h][1-8][a-h][1-8][qrbn]?)/)
  if(!m||/upperbound|lowerbound/.test(line))return
  const [,depth,index,unit,num,uci]=m,b=sfJob.board
  const v=Number(num)*(b.turn()==='w'?1:-1)
  const score=(v>0?'+':v<0?'−':'')+(unit==='mate'?'M'+Math.abs(v):(Math.abs(v)/100).toFixed(2).replace('.',','))
  const pair=sfJob.pairs.get(depth)||[]
  pair[index-1]=[b.move(uci).san,score];b.undo()
  sfJob.pairs.set(depth,pair)
  if(pair[0]&&(pair[1]||sfJob.only)){
   sfJob.result={score:pair[0][1],depth,lines:pair}
   sfPaint(sfJob.result)
  }
 }
}
function sfSet(fen,show=false){
 sfFen=fen||'';sfShown=show
 if(sfJob&&sfJob.fen!==sfFen&&!sfJob.stopped){sfJob.stopped=true;sfWorker.postMessage('stop')}
 $('sfPanel').hidden=false
 $('sfPanel').style.visibility=sfFen?'visible':'hidden'
 if(!sfFen)return
 const b=new Chess(fen)
 $('sfTurn').textContent=b.turn()==='w'?'Ход белых':'Ход чёрных'
 if(b.isGameOver()){
  sfPaint({score:b.isCheckmate()?'Мат':'Ничья',lines:[]})
  return
 }
 sfPaint(sfCache.get(fen))
 sfRun()
}

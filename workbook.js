const levels=['1 · Видим цель','2 · Улучшаем фигуру','3 · Сравниваем планы','4 · Самостоятельный тест']
function moduleOf(x){return x.book?1:x.level===undefined?2:x.level===2?3:x.level}
const principles={
 'Темп пешкой':['Какой пешкой можно потеснить фигуру соперника?','Прежде чем толкнуть пешку, проверьте, где окажется атакованная фигура. Если новое поле лучше прежнего, вы могли помочь сопернику.'],
 'Линия для ладьи':['Найдите вертикаль, где своей пешки перед ладьёй нет.','Посмотрите вверх и вниз по линии. Определите поле вторжения, затем найдите фигуру, которая его защитит.'],
 'Активность короля':['По какому маршруту король приблизится к центру?','В эндшпиле посчитайте ходы до ближайших слабых пешек. Проверьте, не отрежет ли соперник короля шахом.'],
 'Опорный пункт':['Где конь получит поддержку и не попадёт сразу под удар пешки?','Сначала посмотрите, какие пешки могут прогнать коня. Затем сравните, какие цели он атакует до и после манёвра.'],
 'Улучшение фигуры':['У какой лёгкой фигуры мало рабочих полей?','Сравните доступные диагонали слона или маршруты коня. Перед ходом проверьте, не перестанет ли фигура защищать важную пешку.']
}
function unitName(x){
 if(x.book)return 'Капабланка · '+x.motif
 if(x.level===undefined)return positional[x.original][0]
 return x.level===2?'Тест · позиция '+(x.number+1):x.motif
}
function unit(x){
 if(x.book)return [unitName(x),x.idea,x.why]
 if(x.level===undefined)return positional[x.original]
 let prompt=x.level===2?'Без подсказки по теме. Какой план вы выберете и что ответит соперник?':principles[x.motif][0]
 return [unitName(x),prompt,x.why]
}
function workbookUI(){
 const active=mode==='theory'&&topic===3
 $('moduleBar').hidden=!active
 if(!active)return
 const n=moduleOf(current)
 $('level').value=n
 $('principle').textContent=current.book?'Винтер — Капабланка, Гастингс, 1919. Воспроизведите план чёрных из книги. Оценка движка может отличаться.':n===3?'Контрольный блок. Сначала сформулируйте идею самостоятельно.':principles[current.motif]?.[1]||'Сопоставьте свой план с сильнейшим возражением. В конце сравните варианты с партией.'
 $('record').textContent=current.book?'Книга · пример 54 ↗':'Партия ↗'
}
$('level').onchange=()=>{
 const list=syllabus(3)
 resume(3,list.map((_,i)=>i).filter(i=>moduleOf(list[i])===+$('level').value))
}
$('level').replaceChildren(...levels.map((text,i)=>new Option(text,i)))

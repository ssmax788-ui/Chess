from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'local'))
from review import *
import chess.svg,base64
db=connect()
deck=[]
ideas={
'd8g5':'После e6 диагональ d8–g5 открылась. Слон вышел без защиты. Проверьте, может ли соперник отбить ферзя.',
'd7d5':'Пешка на d5 контролирует e4. Если сразу предложить пешку ходом e5, белые могут её забрать.',
'c7c6':'Пешка с c6 защищает d5. Перед развитием фигур укрепите центр.',
'c5d4':'Уберите пешку d4, пока белые развивают слона. После прыжка коня на b5 следите за вилкой на c7.',
'e6d5':'Верните пешку в центре. Так вы восстановите контроль над e4 и оставите ферзя дома.',
'g8f6':'Конь входит в игру с нападением на e4. Заодно освобождается поле для рокировки.',
'd8a5':'Шах заставляет белых реагировать. Посмотрите по пятой горизонтали, где стоит их слон.',
'h7h5':'Пешка берёт под контроль g4 и готова пойти на h4 с нападением на коня g3.',
'd7b6':'Конь с b6 нападает на слона c4. Полученный темп пригодится для борьбы с пешками белых.',
'd8c7':'Ферзь усиливает давление по диагонали c7–h2 и поддерживает слона d6.',
'd5e4':'Уберите центральную пешку с темпом. Взяв на e4, вы нападаете на коня f3.',
'e7e5':'Вскройте центр, пока белые готовят атаку на фланге. Проследите за разменами на e5.',
'h6h5':'Остановите пешку h4. Она больше не может идти вперёд и теснить слона.',
'd7f6':'На f6 идёт конь с d7. Он усиливает контроль над e4 и освобождает диагональ слона c8.',
'b7b5':'Пешка нападает на слона c4. Белым приходится считаться с этой угрозой даже во время атаки.',
'f8e7':'Слон перекрывает связку по диагонали g5–d8 и готовит рокировку.',
'a7a6':'Прогоните коня b5. Он уже смотрит на c7 и мешает спокойно развиваться.',
'g7g5':'Пешка поддерживает f4. Перед рокировкой учитывайте, что пешки королевского фланга уже выдвинуты.',
'f6e4':'Конь остаётся в центре и нападает на f2. Возвращение на g8 потратило бы темп.'
}
for r in repeats(db):
    b=chess.Board(r['fen'])
    line=b.variation_san([])
    moves=[]
    for token in r['line'].split():
        if token.endswith('.'):continue
        moves.append(b.parse_san(token.split('...')[-1]))
        b.push(moves[-1])
    b=chess.Board(r['fen'])
    steps=[]
    for m in moves:
        steps.append(dict(fen=b.fen(),p={chess.square_name(s):p.symbol() for s,p in b.piece_map().items()},legal=[a.uci() for a in b.legal_moves],best=m.uci(),san=b.san(m)))
        b.push(m)
    steps.append(dict(fen=b.fen(),p={chess.square_name(s):p.symbol() for s,p in b.piece_map().items()}))
    k=steps[0]['best']
    print(k,r['san'])
    deck.append(dict(steps=steps,idea=ideas['h6h5'] if r['san']=='h6' else ideas[k],played=r['san'],url=r[8].split(',')[0],freq=len(r[8].split(',')),pool=' / '.join(labels[x] for x in sorted(set(r[7].split(',')))),hist=history(db,r),eco=r['title']))
deck.sort(key=lambda c:c['steps'][0]['best']!='d8g5')
from course import course
course(deck,db,root)
icons={s:'data:image/svg+xml;base64,'+base64.b64encode(chess.svg.piece(chess.Piece.from_symbol(s)).encode()).decode() for s in 'kqrbnpKQRBNP'}
guide=(root/'plans.js').read_text()+'\n'+(root/'guide.js').read_text().replace('EXAMPLES_JSON',(root/'examples.json').read_text())
original=json.loads((root/'strategy.json').read_text())
practice=json.loads((root/'practice.json').read_text())
book=json.loads((root/'classics.json').read_text())
workbook=[x for x in practice if x['level']<2]+book+[dict(x,original=i) for i,x in enumerate(original)]+[dict(x,number=i) for i,x in enumerate(x for x in practice if x['level']==2)]
session='\nconst ninjaBank='+(root/'ninja.json').read_text()+';\nconst bank='+ (root/'theory.json').read_text()+',reserve='+(root/'reserve.json').read_text()+';\n'+(root/'syllabus.js').read_text()+'\n'+(root/'session.js').read_text()
(root/'index.html').write_text((root/'template.html').read_text().replace('CHESS_LIB',(root/'chess.js').read_text()).replace('SESSION_JS','const strategyBank=' +json.dumps(workbook,ensure_ascii=False,separators=(',',':'))+';\n'+(root/'positional.js').read_text()+'\n'+session).replace('DASHBOARD_JS',(root/'dashboard.js').read_text()+'\n'+(root/'workbook.js').read_text()+'\n'+(root/'feedback.js').read_text()).replace('ARCHIVE_JS','const coverage='+(root/'mistakes/report.json').read_text()+';\n'+(root/'archive.js').read_text()).replace('EVALUATION_JS',(root/'evaluation.js').read_text()).replace('NINJA_JS',(root/'ninja.js').read_text()).replace('GUIDE_JS',guide).replace('DECK_JSON',json.dumps(deck,ensure_ascii=False)).replace('ICONS_JSON',json.dumps(icons)))

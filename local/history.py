"""Сводка по всему архиву и поиск известных ошибок по последовательности ходов."""
from review import *
from collections import Counter

def archive_report(db):
    known={}
    for r in db.execute('select * from evaluated where loss>=100 order by depth'):
        key=(r['fen'],r['played'])
        known[key]=r
    positions=defaultdict(list)
    for fen,move in known:positions[fen].append(move)
    with open('history.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Цвет','Темп','ECO','Дебют','Партий','Побед','Ничьих','Поражений','% побед'])
        for black,pool,eco,title,n,wins,draws in db.execute("""select black,pool,eco,title,count(*),sum((result='0-1')=black and result!='1/2-1/2'),sum(result='1/2-1/2') from games group by black,pool,eco,title order by count(*) desc"""):
            w.writerow(['Чёрные' if black else 'Белые',labels.get(pool,'Другие'),eco,title,n,wins,draws,n-wins-draws,round(wins*100/n,2)])
    matches=defaultdict(list)
    cache={}
    for g in db.execute("select * from games where black and pool in ('bullet','blitz') order by stamp desc"):
        pgn=g['pgn'].split('\n\n',1)[1]
        tokens=re.sub(r'\{[^}]*\}|\d+\.+|[?!]',' ',pgn).split()
        b=chess.Board()
        for i,san in enumerate(tokens[:30]):
            if san in ['0-1','1-0','1/2-1/2','*']:break
            key=tuple(tokens[:i+1])
            if key in cache:
                b,hit=cache[key]
            else:
                fen=b.fen() if i%2 else None
                b=b.copy(stack=False)
                m=b.push_san(san)
                hit=(fen,m.uci()) if fen in positions and m.uci() in positions[fen] else None
                if i<9:cache[key]=(b,hit)
            if hit:matches[hit].append((g['pool'],g['url']))
    with open('recurrence.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Пуля','Блиц','Ошибка','Линия Stockfish','Глубина','FEN','Партии'])
        for key,gs in sorted(matches.items(),key=lambda pair:-len(pair[1])):
            r=known[key]
            a=sum(p=='bullet' for p,u in gs)
            w.writerow([a,len(gs)-a,str(r['n'])+'...'+r['san'],r['line'],r['depth'],r['fen'],' '.join(u for p,u in gs)])
    print('Совпадений',sum(map(len,matches.values())))
if __name__=='__main__':archive_report(connect())

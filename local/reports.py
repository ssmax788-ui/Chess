from core import *
from collections import defaultdict, Counter
import csv
labels={'bullet':'Пуля','blitz':'Блиц'}
columns=['Темп','Цвет','Дебют','ECO','Вариант','Партий','В','Н','П','Победы','Ошибки (число партий)','Альтернативы Stockfish','Приоритет','Партии']
def data(db,pool):
    games=db.execute('select * from sample join done using(id) where pool=? order by rn',(pool,)).fetchall()
    mistakes=db.execute('''select m.*,g.title,g.url,g.eco,g.pool from evaluated m join sample g using(id)
    where pool=? and loss>=100 order by loss desc''',(pool,)).fetchall()
    return games,mistakes
def report(db,pool):
    games,mistakes=data(db,pool)
    groups=defaultdict(list)
    errors=defaultdict(lambda:defaultdict(list))
    for g in games:groups[g['eco'],g['title']].append(g)
    for m in mistakes:errors[m['eco'],m['title']][m['fen'],m['played']].append(m)
    output=[]
    for key,gs in groups.items():
        eco,title=key
        opening,_,var=title.partition(': ')
        n=len(gs)
        w,d,l=[sum(g['result']==r for g in gs) for r in ('0-1','1/2-1/2','1-0')]
        items=sorted(errors[key].values(),key=lambda x:(len(x),x[0]['loss']),reverse=True)
        priority=sum((len(ms)+1 if len(ms)>1 else 1)*min(ms[0]['loss'],400) for ms in items)
        bad=[];good=[]
        for ms in items:
            m=ms[0]
            bad.append(f"{m['n']}...{m['san']} ×{len(ms)}")
            good.append(m['line'])
        links=list(dict.fromkeys([m['url'] for ms in items for m in ms]+[g['url'] for g in gs]))
        output.append((priority,n,[labels[pool],'Чёрные',opening,eco,var or '—',n,w,d,l,f'{100*w/n:.1f}%',
            ' · '.join(bad) or '—',' · '.join(good) or '—','Высокий' if priority>=600 else 'Средний' if priority>=200 else 'Низкий',links]))
    return [r for _,_,r in sorted(output,reverse=True)]
def export(db):
    for pool in labels:
        with open(pool+'.csv','w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(columns)
            for row in report(db,pool):writer.writerow(row[:-1]+[' '.join(row[-1])])
        with open(pool+'-moves.csv','w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['Партия','ECO','Дебют','Ход','FEN','Сыграно','Вариант Stockfish','Потеря, сп (мат ≈ 100000)','Глубина'])
            writer.writerows(db.execute('select url,eco,title,n,fen,san,line,loss,depth from sample join evaluated using(id) where pool=? order by rn,n',(pool,)))
if __name__=='__main__':export(connect())

from review import *
db=connect()
counts={row[5]:row[:2] for row in list(csv.reader(open('recurrence.csv'),delimiter=';'))[1:] if row[4]=='16'}
with open('lessons.md','w') as f:
    print('# 20 повторяющихся ошибок SSMax788\n\nСначала закройте ответ и найдите ход чёрных. Частоты приведены для всего архива по точному FEN и ходу. Ссылки ведут к примерам из последних 500 партий каждого темпа. Линии рассчитаны Stockfish 17 на глубине 16.\n',file=f)
    for i,r in enumerate(sorted(repeats(db),key=lambda r:-sum(map(int,counts[r[0]]))),1):
        a,b=counts[r[0]]
        print(f"## {i}. {r[9]}\n\n{history(db,r)}\n\nСыграно {r[2]}...{r[3]} · пуля {a}, блиц {b}.\n\n**Разберите** {r[4]}\n\n"+' · '.join(f'[{labels[p]}]({u})' for p,u in zip(r[7].split(','),r[8].split(',')))+'\n',file=f)

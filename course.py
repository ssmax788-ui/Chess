import chess, chess.engine, chess.pgn,io,os,sqlite3,json,shutil
lines=[
('Скандинавский гамбит','e4 d5 exd5 c6 dxc6 Nxc6 Nf3 e5','Предложите пешку c6. После взятия развейте коня с темпом и займите центр.'),
('Исландский гамбит','e4 d5 exd5 Nf6 c4 e6 dxe6 Bxe6 d4 Bb4+','Отдайте пешку ради развития обоих слонов. Используйте шах на b4.'),
('Португальский гамбит','e4 d5 exd5 Nf6 d4 Bg4 f3 Bf5 c4 e6','Атакуйте ферзя по диагонали. После f3 сохраните слона и подорвите центр.'),
('Будапештский гамбит','d4 Nf6 c4 e5 dxe5 Ng4 Bf4 Nc6 Nf3 Bb4+','Соберите давление на e5 двумя конями и отвлеките белых шахом.'),
('Контргамбит Альбина','d4 d5 c4 e5 dxe5 d4 Nf3 Nc6 g3 Be6','Продвиньте пешку до d4. Она отнимает поле c3 у белого коня.'),
('Волжский гамбит','d4 Nf6 c4 c5 d5 b5 cxb5 a6 bxa6 Bxa6','Вскройте линии a и b ценой пешки. Слон на a6 мешает белым развиваться.'),
('Контргамбит Фалькбеера','e4 e5 f4 d5 exd5 e4 d3 Nf6 dxe4 Nxe4','В ответ на королевский гамбит ударьте по центру. Пешка e4 отнимает у коня поле f3.')]
def course(deck,db,root):
    for title,line,idea in lines:
        b=chess.Board()
        hist=b.variation_san([b.parse_san(line.split()[0])])
        b.push_san(line.split()[0])
        steps=[]
        for token in line.split()[1:]+[None]:
            t=dict(fen=b.fen(),p={chess.square_name(s):p.symbol() for s,p in b.piece_map().items()})
            steps.append(t)
            if token:
                m=b.parse_san(token)
                t.update(legal=[a.uci() for a in b.legal_moves],best=m.uci(),san=b.san(m))
                b.push(m)
        deck.append(dict(steps=steps,idea=idea,hist=hist,eco=title,pool='Гамбит'))
    cache=sqlite3.connect(root/'analysis.db')
    cache.execute('create table if not exists pv(fen primary key,data)')
    from core import engine,evaluate
    if not os.getenv('STOCKFISH') and not shutil.which('stockfish') and (root.parent/'trainer/sf/usr/games/stockfish').exists():
        os.environ['STOCKFISH']=str(root.parent/'trainer/sf/usr/games/stockfish')
    manager=engine()
    e=manager.__enter__()
    def score(b):
        row=cache.execute('select data from pv where fen=?',(b.fen(),)).fetchone()
        if row:return json.loads(row[0])
        cp,line=evaluate(e,b,10)
        v=[cp,line.split()[:3]]
        with cache:cache.execute('insert into pv values(?,?)',(b.fen(),json.dumps(v)))
        return v
    try:
        for i,c in enumerate(deck):
            print(i,flush=True)
            b=chess.Board()
            for word in c['hist'].split():
                if not word.endswith('.'):b.push_san(word)
            if c.get('url'):
                game=chess.pgn.read_game(io.StringIO(db.execute('select pgn from games where url=?',(c['url'],)).fetchone()[0]))
                c['real']=[m.uci() for m in list(game.mainline_moves())[b.ply():b.ply()+4]]
                assert b.san(chess.Move.from_uci(c['real'][0]))==c['played']
            for t in c['steps'][:-1]:
                if not b.turn:
                    t['alts']={}
                    base,pv=score(b)
                    for m in b.legal_moves:
                        if m.uci()==t['best']:continue
                        san=b.san(m)
                        b.push(m)
                        cp,seq=score(b)
                        t['alts'][m.uci()]=[0 if pv and m.uci()==pv[0] else max(0,base-cp),seq,san,b.variation_san([chess.Move.from_uci(x) for x in seq])]
                        b.pop()
                b.push_uci(t['best'])
    finally:manager.__exit__(None,None,None)

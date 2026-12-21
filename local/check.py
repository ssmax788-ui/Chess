from core import *
d=connect()
assert d.execute('pragma integrity_check').fetchone()[0]=='ok'
games=d.execute('select * from sample join done using(id)').fetchall()
assert len(games)==1000
for g in games:
    game=chess.pgn.read_game(io.StringIO(g['pgn']))
    assert not game.errors
    expected=list(game.mainline_moves())[1:30:2]
    found=[r[0] for r in d.execute('select played from moves where id=? order by n',(g['id'],))]
    assert found==[m.uci() for m in expected],g['id']
for r in d.execute('select fen,line from evaluated'):
    b=chess.Board(r[0])
    for san in re.sub(r'\d+\.+',' ',r[1]).split():b.push_san(san)
print('OK')

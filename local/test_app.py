import unittest,tempfile
from unittest.mock import patch
from app import *
class Check(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'test.db'
        with contextlib.closing(connect()) as db,sqlite3.connect(self.path) as dest:db.backup(dest)
        def local():
            db=sqlite3.connect(self.path)
            db.row_factory=sqlite3.Row
            return db
        self.patch=patch('app.connect',local)
        self.patch.start()
        self.client=app.test_client()
    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()
    def test_real(self):
        c=self.client
        self.assertEqual(c.get('/').status_code,200)
        for pool in labels:
            task=c.get('/task/'+pool).json
            self.assertTrue(task['legal'])
            self.assertIn('<svg',c.get('/board/q').text)
            self.assertTrue(c.get('/stats/'+pool).json['rows'])
        b=chess.Board(task['fen'])
        with engine() as e:move=evaluate(e,b,14)[1].split()[0]
        self.assertEqual(c.post('/solve',json={**task,'move':'0000'}).status_code,400)
        self.assertTrue(c.post('/solve',json={**task,'move':move}).json['ok'])
        self.assertNotEqual(c.get('/task/blitz').json['fen'],task['fen'])
        old=c.get('/week').json['days'][-1]
        c.post('/tick',json={})
        self.assertEqual(c.get('/week').json['days'][-1][3],old[3]+10)
if __name__=='__main__':unittest.main()

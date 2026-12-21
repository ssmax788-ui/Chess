from sync import audit
from review import *
while not Path('archive.pgn').exists():
    time.sleep(10)
db=connect()
print(ingest(db,Path('archive.pgn')),flush=True)
audit(db,json.load(open('counts.json')))
analyze(db)
review(db)
export(db)
print('Готово',flush=True)

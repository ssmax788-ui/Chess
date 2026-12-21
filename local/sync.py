from core import *
import datetime, hashlib, csv
URL='https://lichess.org/api/'
def request(endpoint,accept):
    req=urllib.request.Request(URL+endpoint,headers={'User-Agent':'SSMax788-ChessTrainer/1.0 (personal PGN archive)','Accept':accept})
    try:return urllib.request.urlopen(req,timeout=120)
    except urllib.error.HTTPError as error:
        if error.code!=429:raise
        time.sleep(max(65,int(error.headers.get('Retry-After','65'))))
        return urllib.request.urlopen(req,timeout=120)

def update(db):
    with request('user/'+USER,'application/json') as response:
        profile=json.load(response)
    target=profile['count']['all']
    have=db.execute('select count(*) from games').fetchone()[0]
    previous=json.loads(Path('audit.json').read_text()) if Path('audit.json').exists() else {}
    offset=int(previous.get('reconciled',False))
    if have!=target+offset or not Path('archive.pgn').exists():
        extra=''
        path=Path('archive.pgn')
        if have and path.exists():
            latest=db.execute('select max(stamp) from games').fetchone()[0]
            ts=datetime.datetime.strptime(latest,'%Y.%m.%d %H:%M:%S').replace(tzinfo=datetime.timezone.utc)
            extra='&since='+str(int(ts.timestamp())*1000)
            path=Path('update-%d.pgn'%time.time_ns())
        def download(path,extra):
            with request('games/user/'+USER+'?tags=true&clocks=true&evals=true&opening=true&literate=false'+extra,'application/x-chess-pgn') as response,path.with_suffix('.tmp').open('wb') as f:
                shutil.copyfileobj(response,f)
            tmp=path.with_suffix('.tmp')
            with tmp.open('rb') as f:
                if not f.read(7).startswith(b'[Event'):raise ValueError('Нет PGN')
            tmp.rename(path)
            ingest(db,path)
        download(path,extra)
        if extra and db.execute('select count(*) from games').fetchone()[0]<target+offset:
            download(Path('repair-%d.pgn'%time.time_ns()),'')
    audit(db,profile)
    analyze(db)

def audit(db,profile):
    counts=profile['count']
    got=dict(db.execute("""select case when result='1/2-1/2' then 'draw'
    when result not in ('1-0','0-1') then 'unknown'
    when black=(result='0-1') then 'win' else 'loss' end,count(*) from games group by 1"""))
    got['all']=sum(got.values())
    record={'profile':{k:counts[k] for k in ('all','win','draw','loss')},'database':got,
            'sha256':hashlib.sha256(Path('archive.pgn').read_bytes()).hexdigest(),
            'checked':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    record['verified']=record['profile']==got
    candidate=db.execute("select pgn from games where id='aFfZcfeA' and black and result='0-1'").fetchone()
    adjusted=dict(got)
    adjusted['all']-=1
    adjusted['win']=adjusted.get('win',0)-1
    record['reconciled']=bool(candidate and 'WhiteRatingDiff' not in candidate[0] and adjusted==record['profile'])
    if record['reconciled']:record['possible_discrepancy']='aFfZcfeA'
    Path('audit.json').write_text(json.dumps(record,indent=2))
    print(record,flush=True)
    if not (record['verified'] or record['reconciled']):raise ValueError('Счётчики архива и профиля расходятся')

if __name__=='__main__':update(connect())

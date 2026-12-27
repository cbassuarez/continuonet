"""One ordinary call per frozen request and no continuation state."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,os,sys,traceback

for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/'local/round043/transfer'
FROZEN='3444a6a07d7ea6d594b3f59faf46a47b3f16e8a6b1a8bc912d6aed7673a16c7b'
REFERENCE='4017f725191dc6b4c4c6f5b03cb23b09becde88aebfc262e3c32e0edeecf95d6'


def sha(b):return sha256(b).hexdigest()
def encode(v):return json.dumps(v,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()
def fp(v):return sha(encode(v))
def check(path,pin):
    b=path.read_bytes()
    assert sha(b)==pin,path
    return b


def panel():
    assert __debug__ and sys.dont_write_bytecode
    meta=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'freeze.py',meta['method'])
    check(HERE/'PLAN.md',meta['plan'])
    jobs=json.loads(check(HERE/'panel.json',meta['panel']))
    return [(i,j,meta['designs'][j['design']]) for i,j in enumerate(jobs)]


def init(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    m=json.loads((player/('r'+player.parent.name[-3:])/'manifest.json').read_bytes())
    assert m['sha256']==fp(m['files']) and m['sha256'].startswith(player.name[7:])
    for name,h in m['files'].items():check(player/name,h)
    import reader
    assert Path(reader.__file__).parent==player


def read(job,design):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r024.physical.physical24 import analyze
    cfg=job['cfg']
    try:p=reader.chains(**cfg)
    except reader.NoReading as exc:return dict(status='declined',reason=str(exc))
    tr=p['round024']
    midi=reader.verified24(p)
    raw=keyaudit.decode(midi)
    notes,tempo,rate=raw
    rows=p['fingering']['assignments']
    assert cfg['seed']==p['seed'] and cfg['instrument']==p['instrument'] and cfg['school']==tr['school']
    assert sha(midi)==tr['sha256'] and rate==960
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert notes==sorted((round(r['on']*960),round(r['end']*960),r['m'],
                          0 if r['bass'] else 1 if r['hand']=='L' else 2) for r in p['actions'])
    assert len(p['structure'])==design['positions'] and reader.verified24(p)==midi
    req=join29.sevenths(p,None)
    def complete(r):
        try:join29.complete(p,r,rows)
        except (AssertionError,ValueError) as e:return str(e) or type(e).__name__
        return True
    native={i:complete({i:r}) for i,r in req.items()}
    return dict(status='played',midi=sha(midi),rows=rows,fingers=fp(rows),tempo=tempo,
                registration=fp(p['registration']),structure=p['structure'],complete=complete(req),
                by_join=native,recognized=sorted(req),marks=tr['details']['approaches'],
                model=tr['model'],ground=tr.get('ground28'),memory=tr.get('memory42'),
                new={k:v for k,v in tr.items() if '43' in k},cadences=p['cadential']['cadences'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'],
                physical=analyze(p,raw)['summary'])


def once(data):
    i,job,design=data
    try:return dict(index=i,**read(job,design))
    except Exception:return dict(index=i,status='error',error=traceback.format_exc())


def main():
    player=Path(sys.argv[1]).resolve()
    digest=sha(player.with_suffix('.zip').read_bytes())
    if player.parent.name=='round042':assert digest==REFERENCE
    jobs=panel()
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        for k,r in enumerate(pool.map(once,jobs)):
            assert k==r['index']
            rows.append(r)
            if 'error' in r and sum('error' in v for v in rows)<=2:print(k,r['error'],flush=True)
            if (k+1)%16==0:print('completed',k+1,'errors',sum('error' in b for b in rows),flush=True)
    raw=encode(dict(archive=digest,method=sha(Path(__file__).read_bytes()),frozen=FROZEN,results=rows))
    path=DATA/(player.name+'.json')
    DATA.mkdir(parents=True,exist_ok=True)
    if path.exists():assert raw==path.read_bytes()
    else:path.write_bytes(raw)
    print(sha(raw))
    assert not any('error' in r for r in rows)


if __name__=='__main__':main()

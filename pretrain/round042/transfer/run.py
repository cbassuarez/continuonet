"""Ordinary two-job streams, independently replayed on each sealed archive."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,os,sys,traceback
for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/'local/round042/transfer'
FREEZE='56710f75a4a4ba1f01d41a3bedccd5ed76a107000fdcd39d388a0362461ffc07'
REFERENCE='363939e17388e1240a1f0259dd7a4b97d9613a18022becb326f0eeeb5b0f1dd3'


def sha(v):return sha256(v).hexdigest()
def encode(v):return json.dumps(v,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()
def fp(v):return sha(encode(v))
def check(path,pin):
    b=path.read_bytes()
    assert sha(b)==pin,path
    return b


def panel():
    assert __debug__ and sys.dont_write_bytecode
    meta=json.loads(check(HERE/'frozen.json',FREEZE))
    check(HERE/'freeze.py',meta['method'])
    check(HERE/'PLAN.md',meta['plan'])
    return json.loads(check(HERE/'panel.json',meta['panel']))


def init(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    manifest=json.loads((player/('r'+player.parent.name[-3:])/'manifest.json').read_bytes())
    assert manifest['sha256']==fp(manifest['files']) and manifest['sha256'].startswith(player.name[7:])
    for name,h in manifest['files'].items():check(player/name,h)
    import reader
    assert Path(reader.__file__).parent==player


def keys(rows):
    return sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)


def full(previous,physical,pause):
    import keyaudit,substitution15
    from r029.contact import contact29
    rows=[]
    times=[]
    offset=0
    if previous:
        rows=previous['rows'].copy()
        times=previous['tempo'].copy()
        if pause:times.append([previous['cut'],960000])
        offset=previous['cut']+pause
    rows.extend(contact29._shift(r,offset) for r in physical['rows'])
    times.extend([t+offset,b] for t,b in physical['tempo'])
    assert keyaudit.scan(keys(rows),times,960)['passed']
    assert substitution15.verify(keys(rows),times,960,rows)
    return dict(rows=rows,tempo=times,cut=offset+physical['cut'])


def one(cfg,n,past):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r029.contact import contact29
    from r029 import join29
    from r024.physical.physical24 import analyze
    keep=None if past else n
    request=dict(keep=keep,after=past)
    before=fp(request)
    try:
        p=reader.chains(**cfg,continuation=request)
    except reader.NoReading as exc:
        return dict(declined=str(exc)),None
    finally:
        assert fp(request)==before
    data=reader.verified24(p)
    raw=keyaudit.decode(data)
    ns,tempo,rate=raw
    rows=p['fingering']['assignments']
    tr=p['round024']
    log=tr['join29']
    after=log['after']
    body=after['body']
    physical=body['physical']
    assert rate==960 and keys(rows)==ns and keyaudit.scan(*raw)['passed']
    assert substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert body['stages']==(2 if past else 1) and body['closed']==bool(past)
    assert log['before']==(past or {}).get('digest')
    assert fingerprint(body)==after['digest'] and contact29._valid(physical)
    assert log['source']==sha(data)==tr['sha256'] and cfg['seed']==p['seed']
    assert log['keep']==keep and log['resolved']==(past['body']['owed'] if past else [])
    inc,last,due=join29.portion(p,data,keep)
    assert body['owed']==due and body['starts'][-1]==0
    assert inc['cut']==physical['cut'] and keys(inc['rows'])==keys(physical['rows'])
    assert [list(e) for e in inc['tempo']]==[list(e) for e in physical['tempo']]
    required=join29.sevenths(p,keep)
    join29.complete(p,required,physical['rows'])
    if ':763' in cfg['text']:assert n-2 in required
    for rank,pitch in log['resolved']:
        assert p['structure'][0]['voicing'][rank]==pitch
        assert any(r['tick']==0 and r['pitch']==pitch and r['track']==2 for r in physical['rows'])
    if past:
        assert not due and join29.exact(past['body'],join29.previous(join29.score(p['structure'][0])),p['structure'][0]['voicing'])
        assert len(p['structure'])==n+1
    stats=analyze(p,raw)['summary']
    voice=[{k:v for k,v in row.items() if k in ('entry14','type','action','rank','steps','heard20','strikes')
            or '42' in k or 'measured' in k} for row in p['voicelines']]
    extra={k:v for k,v in tr.items() if '42' in k or k in ('measured30','recall')}
    evidence=dict(model=tr['model'],midi=sha(data),source_fingers=fp(rows),emitted=fp(keys(physical['rows'])),
                  fingers=fp(physical['rows']),contacts=physical['rows'],clock=physical['tempo'],cut=physical['cut'],
                  registration=p['registration'],structure=p['structure'],seed=p['seed'],mode=log['mode'],
                  pause=log['pause_ms'],omit=tr['omit'],refusals=log['refusals'],
                  extra=extra,voice=voice,physical=stats,unprepared=p['counterpoint']['unprepared'],
                  parallels=p['counterpoint']['parallels'],owed=due,resolved=log['resolved'],
                  prior=log['before'],digest=after['digest'],closed=body['closed'],history=body['history30'],
                  cadences=p['cadential']['cadences'],movements=tr['details']['approaches'],
                  required=sorted(required),scheduled=p['actions'])
    assert reader.verified24(p)==data
    return evidence,json.loads(encode(after))


def pair(data):
    k,item=data
    jobs=[]
    prior=seq=None
    try:
        for cfg in item['jobs']:
            arm,prior=one(cfg,item['width'],prior)
            jobs.append(arm)
            if not prior:break
            seq=full(seq,prior['body']['physical'],arm['pause'])
            arm['timeline']=fp(seq)
        return dict(index=k,stages=jobs)
    except Exception:return dict(index=k,stages=jobs,error=traceback.format_exc())


def main():
    player=Path(sys.argv[1]).resolve()
    digest=sha(player.with_suffix('.zip').read_bytes())
    if player.parent.name=='round041':assert digest==REFERENCE
    jobs=panel()
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as workers:
        for k,r in enumerate(workers.map(pair,enumerate(jobs))):
            assert k==r['index']
            rows.append(r)
            if 'error' in r and sum('error' in b for b in rows)<=2:print(k,r['error'],flush=True)
            if (k+1)%16==0:print('completed',k+1,'errors',sum('error' in b for b in rows),flush=True)
    out=encode(dict(archive=digest,method=sha(Path(__file__).read_bytes()),frozen=FREEZE,results=rows))
    path=DATA/(player.name+'.json')
    DATA.mkdir(parents=True,exist_ok=True)
    if path.exists():assert out==path.read_bytes()
    else:path.write_bytes(out)
    print(sha(out))
    assert not any('error' in r for r in rows)


if __name__=='__main__':main()

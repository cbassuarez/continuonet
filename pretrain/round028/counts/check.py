"""Full-score native bridge checks, separate from the browser's streaming transport."""
from hashlib import sha256
import json
from math import isclose
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
from unittest.mock import patch
from zipfile import ZipFile
for env in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[env]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round028/player-63e9d31926b2'
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))
BRIDGE=SITE/'public/labs/continuonet/bridge.py'
BANK=ROOT/'local/round023/validation/50e43788b5e3-full-modes.json'
BANK_SHA='6c791cb88aed786be1b7b6ab3f919229d0b2271f8328169450a79981b934bb1c'
LOCK=json.loads((HERE.parent/'receipt.json').read_bytes())['checkpoint']


def initialize():
    assert __debug__
    assert sha256(BRIDGE.read_bytes()).hexdigest()==LOCK['bridge']
    assert sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()==LOCK['model']
    with ZipFile(PLAYER.with_suffix('.zip')) as z:
        meta=json.loads(z.read('r028/manifest.json'))
        assert meta['sha256']==LOCK['checkpoint']
        for name in z.namelist():
            assert z.read(name)==(PLAYER/name).read_bytes()
            if name in meta['files']:
                assert sha256(z.read(name)).hexdigest()==meta['files'][name]
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    assert Path(reader.__file__).resolve().parent==PLAYER
    scope={}
    exec(compile(BRIDGE.read_text(),str(BRIDGE),'exec'),scope)
    return scope['realize']


def panel():
    assert sha256(BANK.read_bytes()).hexdigest()==BANK_SHA
    records=json.loads(BANK.read_bytes())['rows']
    # Final-note fixtures use the real normalized figures, never the two-note
    # lookahead of a streamed opening. All calls use the production retry budget.
    def preset(i,name,n,finish=None):
        row=records[i]
        assert name in row['label'] and not row['post_edits']
        cfg=dict(row['config'],tries=4,passes=n,silent=[],seed=71102)
        cfg.pop('study',None)
        if finish is not None:cfg['finish']=finish
        return name,cfg
    for n in (1,2,3,5,8):
        yield preset(130,'Descending tetrachord',n)
    for n in (1,3,5):
        yield preset(134,'Chromatic lament',n)
    yield preset(34,'Bergamasca',2,'G2*4')
    yield preset(34,'Bergamasca',5,'G2*4')
    yield preset(38,'Descending tetrachord',3)
    yield preset(69,'Durezze e ligature',1)
    # Controls straddling the 32-entry proposal, with and without a final note.
    _,cfg=preset(130,'Descending tetrachord',8)
    del cfg['finish']
    yield 'Tetrachord without final',cfg
    base=dict(key='C',meter=4,instrument='organ',school='continuo',seed=71102,bpm=78,
              timing='micro',closing='key',florid=1,tries=4,silent=[])
    body='C3 D3 E3 F3 | E3 D3 C3 G2 | A2 B2:6 C3 D3 | G2 A2 B2:6 C3'
    ending='A2 D3 G2*2'
    long=body+' | C3 B2:6 A2 G2 | C3 D3 E3 F3 | E3 D3 C3 F3 | '+ending
    yield '31 attacks plus tonic',dict(base,text=long,passes=1,finish='C3*4')
    yield 'Three-note ground',dict(base,text=ending,passes=8,finish='C3*4')
    for degree in ('V','v'):
        item=next(x for x in json.loads((HERE.parent/'frozen.json').read_bytes())['pilot']
                  if x['degree']==degree)
        yield 'Written seventh '+degree,dict(item['cfg'],meter=4,tries=4,silent=[])


def count(s):
    return len(s.replace('|',' ').split())


def check(name,cfg,realize):
    import reader,keyaudit,substitution15,figures
    assert cfg['tries']==4 and not cfg['silent'] and not cfg.get('hands')
    attempts=[]
    played=[]
    generate=reader.chains
    def observe(**kw):
        log=dict(seed=kw['seed'])
        attempts.append(log)
        try:
            p=generate(**kw)
        except Exception as exc:
            log['error']=type(exc).__name__
            if isinstance(exc,reader.NoReading):
                log['stages']=[r.get('stage') for r in exc.args[1]]
            else:
                log['message']=str(exc)[:120]
            raise
        played.append(p)
        return p
    encoded=json.dumps(cfg)
    with patch.object(reader,'chains',observe):
        begin=perf_counter()
        raw=realize(encoded)
        elapsed=perf_counter()-begin
    result=json.loads(raw)
    n=count(cfg['text'])
    size=cfg['passes']*n+count(cfg.get('finish',''))
    row=dict(name=name,request=cfg,entries=size,attempts=attempts,elapsed_s=round(elapsed,6))
    assert [a['seed'] for a in attempts]==list(range(cfg['seed'],cfg['seed']+len(attempts)))
    assert len(attempts)<=4
    if 'error' in result:
        assert not played
        return dict(row,success=False,error=result['error'])
    p,=played
    assert len(attempts)>0 and p['seed']==result['seed']==attempts[-1]['seed']
    assert len(result['bass'])==len(p['bass'])==size
    assert len(p['plans'])==cfg['passes']
    midi=reader.verified28(p)
    assert result['sha256']==sha256(midi).hexdigest()==reader.performance(p)['midi']
    notes,tempo,ppq=keyaudit.decode(midi)
    assert ppq==960
    clock=keyaudit.clock(tempo)
    def sec(tick):return clock(tick)/(ppq*1e6)
    expected=[(m,round(t*ppq)) for m,t,d,*_ in p['bass']]
    sounded=[(m,t) for t,u,m,h in notes if h==0]
    assert expected==sounded
    body=[v[0] for v in figures.read(cfg['text'],cfg['key'])['events']]
    finish=[v[0] for v in figures.read(cfg['finish'],cfg['key'])['events']] if cfg.get('finish') else []
    assert body*cfg['passes']+finish==[m for m,t in sounded]
    err=max(abs(sec(t)-s) for (_,t),s in zip(sounded,result['bass'],strict=True))
    actual=sorted((m,a,b) for m,a,b,_ in result['notes'])
    model=sorted((m,sec(t),sec(u)) for t,u,m,h in notes)
    for (m,a,b),(pitch,start,stop) in zip(actual,model,strict=True):
        assert m==pitch and b>a
        err=max(err,abs(a-start),abs(b-stop))
    assert err<1.e-6 and isclose(sec(round(p['length']*ppq)),result['length'],abs_tol=1.e-6)
    keys=keyaudit.scan(notes,tempo,ppq)
    fingers=substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    assert keys['passed'] and fingers
    return dict(row,success=True,midi=result['sha256'],notes=len(notes),winning_seed=p['seed'],
             seconds=round(result['length'],5),max_seconds_error=err,keys=True,fingers=True)


def main():
    realize=initialize()
    result=[]
    for name,cfg in panel():
        row=check(name,cfg,realize)
        result.append(row)
        print(name,cfg['instrument'],cfg['passes'],row['entries'],row['elapsed_s'],
              row['success'],row['attempts'],flush=True)
    times=[row['elapsed_s'] for row in result]
    assert {r['request']['passes'] for r in result}=={1,2,3,5,8}
    assert {31,32,33}<={r['entries'] for r in result}
    summary=dict(requests=len(result),played=sum(r['success'] for r in result),
                 attempts=sum(len(r['attempts']) for r in result),
                 retried=sum(len(r['attempts'])>1 for r in result),
                 minimum=min(times),median=median(times),maximum=max(times),sum=round(sum(times),6))
    report=dict(checkpoint=LOCK['checkpoint'],bridge=LOCK['bridge'],archive=LOCK['model'],
                fixture=BANK_SHA,summary=summary,cases=result)
    (HERE/'results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(summary)


if __name__=='__main__':
    main()

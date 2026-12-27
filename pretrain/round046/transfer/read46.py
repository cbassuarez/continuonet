"""Capture one verified schedule, action labels and physical line evidence per ordinary call."""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json,sys,traceback
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local'
DATA=LOCAL/'round046/transfer'
spec=spec_from_file_location('driver44',HERE.parents[1]/'round044/transfer/replay.py')
helper=module_from_spec(spec)
spec.loader.exec_module(helper)
PINS=helper.PINS
from capture import sha,check,ProcessPoolExecutor,init,encode,fp
FROZEN='13d0a28a34dbbfc8ab31d44f8587bb4f3f5f44b3e3b1419d68aff575cf54c629'
ARCHIVES={
 'round045/player-6dd3c984d187':'84285b9549e36048c94be14ba5810b7a326161519a8fa328bda4c99ffff861e4',
 'round046/player-6c38808a3485':'c72976bf240740682c77b42135452cd0d49a6e0e303481c51f882e0519324769'}


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    meta=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',meta['plan'])
    check(HERE/'design46.py',meta['method'])
    rows=json.loads(check(HERE/'panel.json',meta['panel']))
    assert len(rows)==80
    return [(i,j,meta['designs'][j['design']]) for i,j in enumerate(rows)]


def read(cfg,design):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r024.physical.physical24 import analyze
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
    actions=[[r['i'],round(r['on']*960),round(r['end']*960),r['m'],r['kind']] for r in p['actions'] if r['hand']=='R']
    lines=[{k:v for k,v in line.items() if k in ('strikes','rank','type','action','entry14','prior','keys','slot')} for line in p['voicelines']]
    return dict(status='played',midi=sha(midi),rows=rows,fingers=fp(rows),tempo=tempo,
                registration=fp(p['registration']),structure=p['structure'],complete=complete(req),
                by_join=native,recognized=sorted(req),marks=tr['details']['approaches'],
                boundaries=p['bass'],length=p['length'],model=tr['model'],ground=tr.get('ground28'),memory=tr.get('memory42'),actions=actions,lines=lines,
                new={k:v for k,v in tr.items() if k.endswith(('43','44','45','46'))},cadences=p['cadential']['cadences'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'],
                physical=analyze(p,raw)['summary'])


def once(data):
    idx,c,d=data
    try:return dict(index=idx,**read(c['cfg'],d))
    except Exception:return dict(index=idx,status='error',error=traceback.format_exc())


def replay(player,pin):
    check(player.with_suffix('.zip'),pin)
    items=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        for i,result in enumerate(pool.map(once,jobs())):
            assert result['index']==i
            items.append(result)
            if 'error' in result and sum('error' in t for t in items)<3:print(result['error'],flush=True)
            if (i+1)%16==0:print(player.name,i+1,flush=True)
    raw=encode(dict(driver=sha(Path(__file__).read_bytes()),archive=pin,frozen=FROZEN,results=items))
    DATA.mkdir(exist_ok=True,parents=True)
    out=DATA/(player.name+'.json')
    if out.exists():assert out.read_bytes()==raw
    else:out.write_bytes(raw)
    print(sha(raw),flush=True)


if __name__=='__main__':
    if len(sys.argv)==1:
        for rel,digest in ARCHIVES.items():replay(LOCAL/rel,digest)
    else:replay(Path(sys.argv[1]).resolve(),sys.argv[2])

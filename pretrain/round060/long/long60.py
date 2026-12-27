"""Serial capture. All archived inputs checked before importing the native reader."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import json,sys,gzip,traceback
from zipfile import ZipFile
D=Path(__file__).resolve().parent
PRE=D.parents[1]
L=PRE.parent/'local'
OUT=L/'round060/long'
PANEL='4db3d728bb86b6d4f5e8b44882e8cde0616a233860e447f126f2f6d8555681e0'
BASE='player-eb77261b36e2'
SEAL='165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515'
sys.path.insert(0,str(PRE/'round042/transfer'))
from run import check,init,keys,fp,encode,sha
def options():
    yield 'plain',dict(ending='plain')
    yield 'ordinary',dict()
    for mode in ('wave','circle','fan','arc'):
        yield mode,dict(stroke=dict(mode=mode,event=0,count=2))
    for bridge in ('neighbor','repeat'):
        yield bridge,dict(stroke=dict(mode='wave',event=0,count=2,bridge=bridge))
    for mode in ('flourish','combined'):
        yield mode,dict(ending=mode)
def jobs():
    panel=json.loads(check(PRE/'round054/trials/panel.json',PANEL))
    assert len(panel)==24
    for i,case in enumerate(panel):
        for name,opts in options():
            yield i,name,dict(case['jobs']['single'],**opts)
def capture(cfg):
    import reader,keyaudit,substitution15,mr09
    from r044 import back44
    from r029 import join29
    from r055 import guard55
    req=deepcopy(cfg)
    try:p=reader.chains(**req)
    except (reader.NoReading,ValueError) as exc:return dict(error='refusal',reason=str(exc)[:500])
    finally:assert req==cfg
    raw=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(raw)
    tr=p['round024']
    perf=tr.get('performance54',{})
    rows=p['fingering']['assignments']
    doc=reader.performance(p)
    assert sha(raw)==doc['midi']==tr['sha256'] and all(p[k]==cfg[k] for k in ('instrument','key','seed'))
    assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert keys(rows)==ns==sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts'])
    assert ns==sorted((round(n['on']*960),round(n['end']*960),n['m'],0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    checks=[]
    if any(doc['summary']['physical'][k] for k in ('missing','unresolved_exact')):checks.append('missing line')
    holds=join29.sevenths(p,None)
    support={}
    try:
        join29.complete(p,holds,rows)
        for i,rule in holds.items():support[i]=[rule['degree'],*[v/join29.MS for v in guard55.coverage(p,i)]]
    except (ValueError,AssertionError) as exc:checks.append('seventh '+str(exc))
    marks=sorted(back44.motions(p)); actual=[m for m in marks if back44.physical(p,m)]
    if marks!=actual:checks.append('motion')
    prior=[]
    for i,(s,v) in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        if v.get('prior'):
            k,m=v['prior'];t=round(s['t']*960)
            prior.append((t,m))
            if s['voicing'][k]!=m or not any((a,pitch,h)==(t,m,2) for a,u,pitch,h in ns):checks.append('prior '+str(i))
    return dict(raw=sha(raw),tempo=tempo,rows=rows,motions=marks,real=actual,prior=prior,support=support,
        issues=checks,registration=fp(p['registration']),bass=fp(p['bass']),trace=perf,slots=p['structure'],
        lines=[{k:v for k,v in r.items() if k in ('flow54','ending54')} for r in p['voicelines']])
def main(player,pin):
    assert __debug__ and sys.dont_write_bytecode
    player=player.resolve()
    if player.name==BASE:assert pin==SEAL
    z=player.with_suffix('.zip');check(z,pin)
    with ZipFile(z) as f:
        for name in f.namelist():
            if not name.endswith('/'):assert f.read(name)==(player/name).read_bytes()
    init(player)
    rows=[]
    for i,name,cfg in jobs():
        try:r=capture(cfg)
        except Exception:r=dict(error='capture',reason=traceback.format_exc()[-850:])
        rows.append(dict(i=i,arm=name,**r))
        if 'error' in r:print(i,name,r['reason'],flush=True)
        if name=='combined':
            print(i,[v.get('error') or v['trace'].get('status','none') for v in rows[-10:]],flush=True)
    info=dict(player=player.name,seal=pin,plan=sha((D/'PLAN.md').read_bytes()),panel=PANEL,
              method=sha(Path(__file__).read_bytes()),rows=rows)
    OUT.mkdir(exist_ok=True,parents=True)
    path=OUT/(player.name+'.json.gz')
    data=encode(info)
    if path.exists():assert gzip.decompress(path.read_bytes())==data
    else:path.write_bytes(gzip.compress(data,mtime=0))
    print(sha(data))
if __name__=='__main__':
    main(*((L/'round059'/BASE,SEAL) if len(sys.argv)==1 else (Path(sys.argv[1]),sys.argv[2])))

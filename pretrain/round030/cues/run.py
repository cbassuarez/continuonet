"""Verified source variants at one retained event, each judged without prior history."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import os,sys,json
for k in ('VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round030/cues'
PLAYER=ROOT/'local/round029/player-1d47a3183c3d'
def sha(x):return sha256(x).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(path,x):
    path.write_text(json.dumps(x,sort_keys=True,separators=(',',':'),default=lambda v:v.item(),allow_nan=False)+'\n')
pin=load(HERE/'frozen.json')
assert __debug__ and sha((HERE/'frozen.json').read_bytes())=='2149706f8201cfaa2beb2ef51c0ff062855dda4f83a0bf37280e3f8728254a5e'
assert all(sha((HERE/n).read_bytes())==d for n,d in pin['inputs'].items())
assert sha(PLAYER.with_suffix('.zip').read_bytes())==pin['archive']
manifest=(PLAYER/'r029/manifest.json').read_bytes()
assert sha(manifest)==pin['manifest']
assert all(sha((PLAYER/n).read_bytes())==d for n,d in json.loads(manifest)['files'].items())
os.chdir(PLAYER)
sys.path.insert(0,str(PLAYER))
import reader,keyaudit,substitution15,acoustics11
from r024.strokes import strokes24
from r024.ledger24 import fingerprint
from r027 import memory27
from r029 import join29
from r029.contact import contact29

class Decline(ValueError):pass

def require(c,why):
    if not c:raise Decline(why)

def assess(p,item,prior=None):
    cfg=item['cfg']
    k,n=item['k'],item['keep']
    assert p['seed']==cfg['seed'] and p['instrument']==cfg['instrument']
    assert len(p['bass'])==len(p['structure'])==n+2
    assert all(s['event']==i and not s['part'] for i,s in enumerate(p['structure']))
    midi=reader.verified29(p)
    if 'strokes24' in p:assert strokes24.verify(p)==midi
    notes,tempo,ppq=d=keyaudit.decode(midi)
    assert ppq==960 and keyaudit.scan(*d)['passed']
    assert substitution15.verify(*d,p['fingering']['assignments'])
    try:
        j=join29.judge(p,dict(keep=n,after=prior),join29.state_of(prior),None)
    except (AssertionError,ValueError) as exc:
        raise Decline('continuation '+str(exc)[:120]) from exc
    state=join29.state_of(j['after'])
    assert j['source']==sha(midi) and j['before']==(prior['digest'] if prior else None)
    physical=state['physical']
    assert contact29._valid(physical)
    start=state['starts'][-1]
    length=physical['cut']-start
    clock=keyaudit.clock(tempo)
    def tick(t):return round(t*ppq)
    bass=[(tick(t),m,clock(tick(t))) for m,t,*_ in p['bass'][:n+1]]
    assert length==bass[-1][0] and sorted((t,m) for t,u,m,h in notes if h==0 and t<length)==[(t,m) for t,m,c in bass[:n]]
    # At a verified boundary use only the clipped, re-fingered emitted rows, including
    # the full releases of keys struck in this stage. The fifth attack is a cutoff.
    rows=[contact29._shift(r,-start) for r in physical['rows'] if r['tick']>=start]
    assert len(rows)==j['notes']
    current=[(t-start,u) for t,u in physical['tempo'] if t>=start]
    assert current==[(t,u) for t,u in tempo if t<length]
    upper=sorted((r['tick'],r['pitch'],clock(r['tick'])) for r in rows if r['track']==2)
    slots=p['structure'][:n]
    xs=memory27.observe(slots,cfg['meter'],bass,upper,n)
    assert len(xs)==n and all(x is not None for x in xs)
    a,b=[t for t,m,u in bass[k:k+2]]
    inside=lambda t,h:h==2 and a<=t<b
    selected=[r for r in rows if inside(r['tick'],r['track'])]
    outgoing=any(r['end']>b for r in selected)
    mask=lambda rs:[r for r in rs if not inside(r['tick'],r['track'])]
    # Compare all committed details directly. Digests are for the compact report.
    registration=acoustics11.registered(p)
    outside={key:p[key] for key in ('structure','seed','meter','instrument','key','expanded','bass','registration')}
    outside.update(tempo=tempo,ppq=ppq,actions=[(r,int(octave)) for r,octave in zip(p['actions'],registration,strict=True)
          if not inside(tick(r['on']),2 if r['hand']=='R' else 0)],
          notes=[r for r in notes if not inside(r[0],r[3])],
          assignments=mask(p['fingering']['assignments']),committed=mask(rows),
          physical_tempo=physical['tempo'],cut=physical['cut'],starts=state['starts'],pause=j['pause_ms'],
          last=state['last'],owed=state['owed'])
    return dict(sha256=sha(midi),after=j['after']['digest'],features=xs,flag=int(xs[k][0]+.5),
        pause=j['pause_ms'],edits=j['edits'],contacts=len(rows),strikes=len(selected),
        window=[a,b],duration_ms=(clock(b)-clock(a))/960000,outgoing=outgoing,outside=outside)

def compare(x,y,cfg,k):
    assert x['sha256']!=y['sha256']
    require(not x['outgoing'] and not y['outgoing'],'edited key crosses next bass')
    for key in x['outside']:
        require(x['outside'][key]==y['outside'][key],'changed '+key)
    assert x['window']==y['window'] and x['duration_ms']==y['duration_ms']
    a,b=x['features'],y['features']
    assert a[:k]==b[:k] and a[k+1:]==b[k+1:] and a[k][1:]==b[k][1:]
    assert x['flag'] in (0,1) and y['flag'] in (0,1)
    common=x['outside']
    output={key:[x[key],y[key]] for key in ('sha256','after','features','strikes','contacts','edits')}
    return dict(output,flags=[x['flag'],y['flag']],changed=x['flag']!=y['flag'],
        outside=fingerprint(common),window=x['window'],duration_ms=x['duration_ms'],
        pinned=len(common['committed']),pause_ms=x['pause'])

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    report=[]
    pairs=[]
    for i,item in enumerate(pin['cases']):
        cfg=item['cfg']
        k=item['k']
        row=dict(index=i,design=item['design'],seed=cfg['seed'],instrument=cfg['instrument'],outcomes={})
        report.append(row)
        try:
            p=reader.chains(**cfg)
            x=assess(p,item)
        except reader.NoReading as exc:
            row['failed']=[r.get('stage') for r in exc.args[1]]
            continue
        except Decline as exc:
            row['failed']=str(exc)
            continue
        row.update(sha256=x['sha256'],outgoing=x['outgoing'])
        chosen=set()
        for mode in pin['modes']:
            q=strokes24.apply(p,mode,event=k)
            log=q['strokes24']
            assert log['reference']==x['sha256']
            if not log['applied']:
                assert sha(reader.verified29(q))==x['sha256']
                row['outcomes'][mode]=log['declines'][0]['reason']
                continue
            assert log['change']['event']==k
            try:
                y=assess(q,item)
                data=compare(x,y,cfg,k)
            except Decline as exc:
                row['outcomes'][mode]=str(exc)
                continue
            category='changed' if data['changed'] else 'control'
            row['outcomes'][mode]=category
            pairs.append(dict(item,**data,index=i,mode=mode,first=category not in chosen))
            chosen.add(category)
        assert sha(reader.verified29(p))==x['sha256']
        if i%12==11:
            print(i+1,item['design'],Counter(('changed' if v['changed'] else 'control') for v in pairs if v['design']==item['design']),flush=True)
    target=HERE/'pairs.json'
    if target.exists():
        assert fingerprint(pairs)==fingerprint(load(target))
    else:
        save(target,pairs)
    save(OUT/'log.json',report)
    def summary(items):
        found=[v for v in pairs if v['index'] in {r['index'] for r in items}]
        changed={v['index'] for v in found if v['changed']}
        controls={v['index'] for v in found if not v['changed']}
        return dict(requests=len(items),outgoing=sum(r.get('outgoing',False) for r in items),played=sum('failed' not in r for r in items),changed=len(changed),
            controls=len(controls),both=len(changed&controls),successful=len(controls|changed),
            outcomes=Counter(v for r in items for v in r['outcomes'].values()),
            modes={str(flag):Counter(v['mode'] for v in found if v['changed']==flag) for flag in [True,False]})
    totals=summary(report)
    result=dict(totals=totals,
        by={f:{v:summary([r for r in report if r[f]==v]) for v in sorted({r[f] for r in report})}
            for f in ('design','instrument')},
        inputs={n:sha((HERE/n).read_bytes()) for n in ('run.py','frozen.json','pairs.json')},
        log=sha((OUT/'log.json').read_bytes()))
    save(HERE/'results.json',result)
    print(totals)

if __name__=='__main__':main()

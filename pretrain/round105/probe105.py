"""Log the available hand at the instant the inherited player can enter a wave."""
from collections import Counter,defaultdict
from pathlib import Path
import json,gzip,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round104'))
from panel104 import read,run,pan,save,patch,presets
def inspect(p,i,quiet):
    s=p.env.sl[i]
    e,k=p.env,p.kb
    keys=e.path[i]
    reasons=dict(quiet=bool(quiet or i in p.omit),divided=bool(s.part or len(e.parts[s.event])!=1),
        figure=s.role not in ('_','53','6'),cadence=i in k.cad.starts or i in k.cad.land,
        hemi=bool(getattr(s,'hemi',0)),sixth=bool(getattr(s,'sixth19',None)),
        promised=i in p.forced or bool(p.due or p.pending or getattr(p,'support21',None)),
        prior=bool(p.log[-1].get('prior')),active=p.log[-1]['action']!='base',runner=bool(p.hold_bass_run(i)),
        ties=bool(e.carry[i] or e.leave[i] or e.enter[i] or e.carry[i+1]),
        sounding=any(n['u']>p.a for n in p.held),
        grip=len(set(keys))!=3 or keys[0]<max(48,s.b+3) or keys[-1]-keys[0]>12)
    return [k for k,v in reasons.items()if v]
def probe(offer):
    def observed(p,i,events,quiet):
        if i<len(p.env.sl)-1 and hasattr(p,'log') and p.log:
            p.log[-1]['available105']=inspect(p,i,quiet)
        return offer(p,i,events,quiet)
    return observed
def ranges(xs):
    run=0
    for b in xs:
        if b:run+=1
        elif run:
            yield run
            run=0
    if run:yield run
def capture():
    spec=run.init('104')
    import reader
    from r054 import flow54,perform54
    from r042 import memory42
    rows=[]
    with patch.object(flow54,'offer',probe(flow54.offer)):
        for tag,c,ref in read('104'):
            if tag[-1]!=1 or c['instrument']=='organ' or 'failed'in ref:continue
            p=reader.chains(**c);t=p['round024']
            assert t['sha256']==ref['midi']
            n=len([s for s in c['text'].split()if s!='|'])*c['passes']
            before=t.get('performance54',{})
            spans=[(u['event'],u['count'])for u in perform54.spans(p,dict(mode='wave'),n,False)]
            blocked=memory42.protected(p)
            cad={p['structure'][z[k]]['event']for z in p['cadential']['cadences'] for k in ['approach','arrival']}
            facts=[]
            for i,(v,s)in enumerate(zip(p['voicelines'],p['structure'],strict=True)):
                j=s['event']
                if j>=n:continue
                meta=dict(event=j,d=s['d'],offset=s['t'],part=s['part'],role=s['role'],cycle=s['cycle'],
                    action=v['action'],family=v.get('family'),kind=v.get('type'),prior=bool(v.get('prior')),
                    observed=v.get('available105'),protected=j in blocked,cadence=j in cad,
                    flow=v.get('flow54',{}).get('mode'),shape=len(v.get('keys',())))
                facts.append(meta)
            wanted=before.get('wanted_roll') or {}
            rows.append(dict(tag=tag,span=spans,meter=c['meter'],style=c['style'],seed=c['seed'],sha=t['sha256'],
                             wanted=wanted.get('mode'),tried=before.get('attempts',[]),facts=facts))
            if len(rows)%24==0:print(len(rows),tag,flush=True)
    run.write(L/'development.json.gz',dict(checkpoint=spec['checkpoint'],rows=rows))
def rows():
    data=json.loads(gzip.decompress((L/'development.json.gz').read_bytes()))
    assert data['checkpoint']==json.loads((D.parent/'round104/candidate.json').read_bytes())['checkpoint']
    return data['rows']
def summary():
    counts=defaultdict(Counter)
    for job in rows():
        for name in [job['tag'][0],'all']:
            a=counts[name]
            a['cases']+=1
            a['any_written_span']+=bool(job['span'])
            a['asked']+=job['wanted']not in (None,'elide')
            a['any_played']+=any(r['flow']for r in job['facts'])
            f=job['facts']
            a['slots']+=len(f)
            a['seen']+=sum(r['observed']is not None for r in f)
            a['division']+=sum(r['kind']=='diminution' for r in f)
            a['long_divisions']+=max(ranges(r['kind']=='diminution' for r in f),default=0)>=3
            ready=[r['observed']==[] and not r['protected']for r in f]
            a['available']+=sum(ready)
            longest=max(ranges(ready),default=0)
            a['longest']=max(longest,a['longest'])
            for size in [2,3,4,6,8]:
                a['possible_'+str(size)]+=longest>=size
            for r in f:
                if r['observed']is not None:a.update(r['observed'])
    save(D/'inventory.json',counts);print(counts['all'])
if __name__=='__main__':
    capture()
    summary()

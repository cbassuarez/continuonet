"""Audit delivered contacts. Treat an independent literal-figure hit as presence only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel170 import L,load,Counter,json
from statistics import mean
def dry(slot,pc=None):
    life={int(k):v for k,v in json.loads(next((L.parent/'round165').glob('player-*/r117/ring.json')).read_bytes()).items()}
    uncovered=0;edge=0
    for a,b,m in sorted(slot['spans']):
        if pc is not None and m%12!=pc:continue
        uncovered+=max(0,a-edge)
        edge=max(edge,min(b,a+life.get(m,0)))
    return round(uncovered+max(0,slot['ms']-edge),2)
def summary(s):
    chords=[tuple(sorted(c))for _,c in s['groups'][1:]if len(c)>1]
    repeat=len(chords)-len(set(chords))
    openings=[0]+[t for t,_ in s['groups']]+[s['ms']]
    gap=max(y-x for x,y in zip(openings,openings[1:]))
    return Counter(contacts=len(s['contacts']),groups=len(s['groups']),chords=len(chords),
        repeats=repeat,foreign=any(p%12 not in s['pcs']for t,u,p in s['contacts']),
        gap=round(gap),dry=round(dry(s)),voiceless=not s['contacts'])
def pair(k,a,b,strict=True):
    if 'failed'in a or 'failed'in b:
        assert a.get('failed')==b.get('failed'),(k,a.get('failed'),b.get('failed'))
        return dict(status='failed')
    for name in ('seed','lower','tempo','positions','lhTurns','bass','wanted','hits','correctBass','prior','join'):
        assert a.get(name)==b.get(name),(k,name,a.get(name),b.get(name))
    changes=[]
    for s,t in zip(a['slots'],b['slots'],strict=True):
        x=t['change']
        if not x:
            if strict:
                assert s['fingers']==t['fingers'],(k,s['i'],'changed finger')
                assert s['contacts']==t['contacts'],(k,s['i'],'changed contact')
            continue
        assert b['level']==1 and not t['omit'] and not t['denied']
        assert s['pcs']==t['pcs'] and s['grip']==t['grip']
        assert s['action']==t['action']=='base' and s['role']in ('_','53','6','63')
        removed=x['replaced'];notes=x['notes']
        assert len(notes)<=len(removed)and len(t['contacts'])-len(s['contacts'])==len(notes)-len(removed),(k,s['i'],'contact cost')
        removed_at={(a,m)for a,m in removed}
        parent={(a,m)for a,u,m,f in s['fingers']}
        current={(a,m)for a,u,m,f in t['fingers']}
        assert removed_at<=parent and (parent-removed_at)|{(a,m)for a,u,m in notes}==current
        assert len(notes)in (2,4)
        assert notes[-1][2]in s['grip']
        assert notes[-1][0]==max(t for t,m in removed if m==notes[-1][2])
        home=notes[-1][2]
        charge=[]
        for j,(tick,off,p)in enumerate(notes):
            if j%2:assert p==home
            else:
                assert p%12 not in t['pcs'] and abs(p-home)in (1,2)
                prohibited={7}if s['role']in ('6','63')else {8,9}
                assert (p-t['bass'])%12 not in prohibited
                assert off<notes[j+1][0]
                charge.append(p-home)
        assert charge[0]*x['direction']>0 and (len(notes)==2 or charge[0]*charge[1]<0)
        old=summary(s);new=summary(t)
        deficit={pc:round(dry(t,pc)-dry(s,pc),2)for pc in t['pcs']}
        assert dry(t)-dry(s)<=1.03 and max(deficit.values())<=180.04,(k,t['i'],'exhausted',deficit)
        changed={p for p in charge}
        now=[(a,b,m)for a,b,m in t['contacts']if m%12 not in s['pcs']]
        assert len(now)==len(notes)//2 and all(40<=b-a<130 for a,b,m in now)
        q=[(a,b,m,f)for a,b,m,f in t['fingers']if (a,m)in {(u,n)for u,v,n in notes}]
        changes.append(dict(slot=t['i'],direction=x['direction'],removed=removed,gesture=q,
            spent=len(removed)-len(notes),old=dict(old),new=dict(new),deficit=deficit,
            before=s['contacts'],after=t['contacts'],meter_ms=t['ms'],role=t['role'],grip=t['grip']))
    assert len(changes)<=1
    if strict:
        assert bool(changes)==(a['midi']!=b['midi']),(k,changes,a['midi'],b['midi'])
    return dict(status='changed'if changes else 'same',steps=changes,n=b['n'],wanted=b['wanted'],hits=b['hits'],
                lhs=b['lhTurns'],seed=b['seed'])
def report(pairs):
    status=Counter(z['status']for z in pairs.values())
    steps=[s for r in pairs.values()for s in r.get('steps',[])]
    counts={k:sum(z.get(k,0)for z in pairs.values())for k in ('n','wanted','hits','lhs')}
    data={k:dict(sum((Counter(s[k])for s in steps),Counter()))for k in ('old','new')}
    costs=[v for s in steps for v in s['deficit'].values()]
    return dict(count=len(pairs),status=dict(status),**counts,**data,shapes=dict(Counter(len(s['gesture'])for s in steps)),
        min_deficit=min(costs,default=None),max_deficit=max(costs,default=None),sum_deficit=round(sum(costs),2))
def compare(name,arm='matched'):
    a,b=[load('165',m,name)for m in ('normal',arm)]
    assert a.keys()==b.keys()
    pairs={k:pair(k,a[k],b[k])for k in a}
    print(name,arm,report(pairs))
    (L/f'check-{name}-{arm}.json').write_text(json.dumps(dict(results=report(pairs),rows=pairs),indent=1))
if __name__=='__main__':compare(*sys.argv[1:])

"""Weight every legal schedule by the probability all earlier sites declined."""
from pathlib import Path
import sys,json
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from measure import mass,learn,events,source

def load(f):return json.loads(f.read_bytes())

def condition(records,atoms,independent):
    mass_by_outcome=defaultdict(float)
    by_site=[]
    for r in records:
        fail=1.
        for site in r['events']:
            selected=0.
            for k,pair in enumerate(site['outcomes']):
                if not pair:continue
                i,j=divmod(k,12)
                density=atoms[i,0]*atoms[j,0] if independent else (atoms[i,0] if i==j else 0.)
                selected+=density
                if density:
                    mass_by_outcome[tuple(pair)]+=density*fail
            if selected>0:
                by_site.append(dict(id=r['id'],event=site['event'],mass=fail*selected))
            fail*=max(0,1.-selected)
    total=sum(mass_by_outcome.values())
    assert abs(total-sum(v['mass'] for v in by_site))<1e-8
    rows=[[w/total,(g+h)/1000,g/(g+h)] for (g,h),w in mass_by_outcome.items()]
    return np.array(rows),dict(expected=total,positions=by_site)

def main():
    sites=load(D/'sites.json')
    rows=load(D/'sweep.json')['rows']
    atoms=np.array(load(source/'roll48.json')['atoms'])
    records=sites['records']
    assert [r['id'] for r in rows]==[r['id'] for r in records]
    # Reconstruct the unconditional production draw at every event from the global seed.
    for row,rec in zip(rows,records,strict=True):
        winner={}
        for site in rec['events']:
            j=site['event']
            u=np.random.default_rng([row['seed'],j,49051]).random()
            cell=int(np.searchsorted(atoms[:,0].cumsum(),u,side='right'))
            gaps=site['outcomes'][13*cell]
            if gaps:
                winner=dict(cell=cell,gaps=gaps,event=j)
                break
        assert winner=={k:v for k,v in row['rise'].items() if k in ('cell','gaps','event')}
    matched=[r for r in rows if 'event' in r['rise'] and r['rise']['event']==r['even'].get('event')]
    all_pairs=[dict(id=r['id'],change=max(abs(a-b) for a,b in zip(r['rise']['shifts'],r['even']['shifts']))) for r in matched]
    tests={m:mass([r[m] for r in matched]) for m in ('rise','even')}
    # Score-only controls. Hold width fixed and discard the observed split.
    tests['equal_split']=tests['rise'].copy()
    tests['equal_split'][:,2]=.5
    stable=[r for r in rows if 'event' in r['even'] and
            all(c.get('event')==r['even']['event'] for c in r['cells'])]
    tests['all_cells']=mass([c for r in stable for c in r['cells']])
    tests['same_even']=mass([r['even'] for r in stable])
    result=dict(universal_same_host=[r['id'] for r in stable],archive=sites['archive'],matched=all_pairs,
                trials=144*sum(len(r['events']) for r in records),scores={})
    for label in ('coupled','independent'):
        tests[label],result[label]=condition(records,atoms,label=='independent')
    measured=learn.prepare(events(),True)
    for index in (4,5):
        held=[r for r in measured if r['work']==index]
        y=np.array([r['y'] for r in held])
        w=learn.weights(held)
        scores=result['scores'][index]={}
        for label,dist in tests.items():
            scores[label]=learn.dist(y,w,dist)
        print(index,{name:round(v['gaps_ms'],3) for name,v in scores.items()})
    print(result['trials'],result['coupled']['expected'],result['independent']['expected'],all_pairs)
    (D/'selection.json').write_text(json.dumps(result,indent=1)+'\n')

if __name__=='__main__':main()

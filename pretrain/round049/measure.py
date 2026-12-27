"""Measure timing after cuts and guards, conditional on actually sounding a roll."""
import sys,json
from pathlib import Path
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
source=D.parent/'round048/roll'
sys.path.insert(0,str(source))
import learn
from inventory import events


def mass(items):
    points=[]
    for item in items:
        x,y=item['gaps']
        points.append([1/len(items),(x+y)/1000,x/(x+y)])
    return np.array(points)

def main():
    observed=learn.prepare(events(),True)
    summary=json.loads((D/'sweep.json').read_bytes())
    data=summary['rows']
    atoms=np.array(json.loads((source/'roll48.json').read_bytes())['atoms'])
    accepted=[c for s in data for c in s['cells'] if 'event' in c]
    first={m:[s[m] for s in data if 'event' in s[m]] for m in ('rise','even')}
    cells=[sum('event' in s['cells'][i] for s in data) for i in range(len(atoms))]
    any_host=sum(any('event' in c for c in s['cells']) for s in data)
    changed_hosts=sum(len(set(c['event'] for c in s['cells'] if 'event' in c))>1 for s in data)
    result=dict(archive=summary['archive'],calls=len(data),potential=len(data)*12,
                cell_counts=cells,accepted=len(accepted),any_host=any_host,changed_hosts=changed_hosts,
                public={m:len(items) for m,items in first.items()},
                same_host=sum('event' in r['rise'] and r['rise']['event']==r['even'].get('event') for r in data),
                universal=sum(all('event' in c for c in s['cells']) for s in data),
                tv=.5*sum(abs(c/len(accepted)-p) for c,(p,_,_) in zip(cells,atoms)),
                max_error=max(abs(sum(c['gaps'])-1000*atoms[c['cell'],1]) for c in accepted),
                requests_by_reason=Counter(reason for s in data for c in s['cells']
                                 if 'reasons' in c for reason in c['reasons']),
                scores={})
    tests=dict(fixed=np.array([[1,*learn.R025]]),trained=atoms,played=mass(accepted),
               seeded=mass(first['rise']),even=mass(first['even']))
    for index in (4,5):
        held=[r for r in observed if r['work']==index]
        y=np.array([r['y'] for r in held])
        weights=learn.weights(held)
        scores=result['scores'][index]={}
        for label,dist in tests.items():
            scores[label]=learn.dist(y,weights,dist)
        print(index,{name:round(v['gaps_ms'],3) for name,v in scores.items()})
    print({k:v for k,v in result.items() if k!='scores'})
    (D/'timing.json').write_text(json.dumps(result,indent=1)+'\n')

if __name__=='__main__':main()

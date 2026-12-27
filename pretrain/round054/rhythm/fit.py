"""Aggregate work-weighted contour and rate laws. No fitting from held partitions."""
from collections import defaultdict, Counter
from itertools import product
from math import log
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
DATA=HERE.parents[2]/'local/round054/rhythm'

def signatures(size):
    return sorted({''.join(r) for r in product("012",repeat=size)
                  if len(set(r))==3 and all(x!=y for x,y in zip(r,r[1:]))})

def orbit(profile):
    return min(profile[i:]+profile[:i] for i in range(len(profile)))

def get(groups, split, family, size, kind, only=None):
    by=defaultdict(lambda:defaultdict(Counter))
    for key,counts in groups.items():
        stage,composer,work=key.split('|')
        if stage!=split:
            continue
        for token,n in counts.items():
            f,z,rate,k,*w=token.split('/')
            if (f,int(z),k)==(family,size,kind) and (only is None or only==rate):
                by[composer][work][(rate,w[0],w[-1])]+=n
    return by

def law(by):
    seq=[]
    for c,works in by.items():
        for g,counts in works.items():
            for (rate,prev,y),n in counts.items():
                w=n/counts.total()/len(works)/len(by)
                seq.append((c,g,n,w,rate,prev,y))
    def table(fn):
        weights=Counter()
        raw=Counter()
        which=defaultdict(set)
        for c,g,n,w,rate,prev,y in seq:
            j=fn(rate,prev,y)
            weights[j]+=w
            raw[j]+=n
            which[j].add((c,g))
        return {j:[round(v,7),raw[j],len(which[j]),len(set(c for c,g in which[j]))]
                for j,v in sorted(weights.items())}
    base=dict(transitions=sum(n for c,g,n,w,r,x,y in seq), groups=sum(map(len,by.values())),
              composers={c:len(works) for c,works in by.items()},
              exact=round(sum(w for c,g,n,w,r,x,y in seq if x==y),7),
              orbit=round(sum(w for c,g,n,w,r,x,y in seq if orbit(x)==orbit(y)),7),
              rates=table(lambda r,x,y:r), contour=table(lambda r,x,y:y),
              rotated=table(lambda r,x,y:orbit(y)))
    return base,seq

def score(seq,pop,size):
    labels=signatures(size)
    assert all(y in labels and x in labels for _,_,_,_,_,x,y in seq)
    p={y:.05/len(labels)+.95*pop['contour'].get(y,[0])[0] for y in labels}
    ranks=Counter()
    works=defaultdict(Counter)
    for c,g,n,w,r,x,y in seq:
        tests={'marginal':p[y], 'uniform':1/len(labels),
               'half_copy':.5*p[y]+.5*(x==y), 'literal95':.05/len(labels)+.95*(x==y)}
        for name,prob in tests.items():
            loss=-w*log(prob)
            ranks[name]+=loss
            works[c,g][name]+=loss
    if not seq:
        return None
    return {'log_loss':{k:round(v,6) for k,v in sorted(ranks.items())},
            'groups_better_than_marginal':sum(z['half_copy']<z['marginal'] for z in works.values()),
            'groups_better_than_uniform':sum(z['half_copy']<z['uniform'] for z in works.values())}

def main():
    d=json.loads((DATA/'counts.json').read_text())
    groups=d.pop('groups')
    d['allocation']=Counter(k.split('|')[0] for k in groups)
    weights={}
    grid={}
    for family,kind,size in product(('broad','triad'),('change','floor'),(3,4,6)):
        key=f'{family}.{kind}.{size}'
        pop,_=law(get(groups,'fit',family,size,kind))
        weights[key]=pop
        grid[key]={}
        for split in ('test','external'):
            pooled,seq=law(get(groups,split,family,size,kind))
            grid[key][split]={**pooled, 'score':score(seq,pop,size)}
    # Secondary sensitivity, use only the directly usable four attacks per quarter.
    key='broad.change.4.rate4'
    pop,_=law(get(groups,'fit','broad',4,'change','4'))
    weights[key]=pop
    grid[key]={}
    for split in ('test','external'):
        pooled,seq=law(get(groups,split,'broad',4,'change','4'))
        grid[key][split]={**pooled,'score':score(seq,pop,4)}
    for name,data in [('law54.json',weights), ('held.json',dict(**d,held=grid))]:
        (HERE/name).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for k,test in grid.items():
        print(k,*( (v['transitions'],v['groups'],v['score']) for v in test.values()))

if __name__=='__main__':
    main()

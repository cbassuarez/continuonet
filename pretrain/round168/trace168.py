"""Enumerate initial guide choices, then compare to independently reissued ordinary reader notes."""
from pathlib import Path
import sys,json
import numpy as np
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import SOURCE,mount,play,compact,L

def graph(c):
    import decisions as dc
    from play import Env
    options={k:v for k,v in c.items() if k in ('text','key','bpm','instrument','passes','seed','finish','closing','meter')}
    if type(options['meter'])==str:
        n,d=map(int,options['meter'].split('/'));options['meter']=4*n/d
    e=Env(**options,sixth_model='trained')
    layers,edges,opening=e.graph
    alphas=[opening]
    for edge in edges:
        row=alphas[-1]@edge
        alphas.append(row/row.sum())
    def draw(seed):
        rng=np.random.default_rng(seed+9089)
        k=dc.draw(alphas[-1],rng)
        path=[layers[-1][k]]
        for i in reversed(range(len(edges))):
            k=dc.draw(alphas[i]*edges[i][:,k],rng)
            path.append(layers[i][k])
        return path[::-1]
    assert draw(c['seed'])==e.path
    return e,draw

def check(c,fn):
    e,draw=graph(c)
    rows=[]
    for s in range(1371000,1374000):
        path=draw(s)
        grip=path[3]
        if 2 not in {m%12 for m in grip}:continue
        r,p=play(fn,dict(c,seed=s))
        earlier=compact(r,p)
        if p is None:raise ValueError((s,r))
        assert r['seed']==p['seed']==s
        mods=[(h['m'],h['on'],h['end'],h['kind'])for h in p['actions']if 9<=h['on']<12 and h['hand']=='R']
        print(s,grip,earlier['grip'],[(n,round(b-a,2))for n,a,b,j in mods if n%12 in (0,2)],flush=True)
        rows.append(dict(initial=grip,performance=earlier))
    (L/'grips.json').write_text(json.dumps(rows,indent=1))

if __name__=='__main__':
    spec,fn=mount()
    original=json.loads(SOURCE.read_bytes())
    check(original['jobs'][0],fn)

"""Count incoming edges and local triples, independently of learned scores."""
from run import *
from study import TEST
import shadow
from itertools import product

class HaveGraph(Exception):pass

def edges(c):
    counts=[]
    def watch(sl,home,seed,octaves=(),graph=None,excluded=None):
        g=[]
        grip(sl,home,seed,octaves,g,excluded)
        for j,(x,dest) in shadow.mark(sl).items():
            a,b,d=sl[j-1:j+2]
            us,vs,ws=g[0][j-1:j+2]
            holds=[(u,v) for u,v in product(us,vs) if any(k==m and m%12==x for k,m in zip(u,v))]
            legal=[(u,v)for u,v in holds if not voices.parallel(a,b,u,v)]
            triples=0
            for (u,v),w in product(legal,ws):
                cp=voices.audit([a,b,d],[u,v,w])
                if cp['unprepared'] or cp['parallels'] or any(m[-1] is None for m in cp['required_motion']):continue
                rank=next(m[-1] for m in cp['required_motion'] if m[0]==1 and m[2]==x)
                if u[rank]==v[rank]:triples+=1
            counts.append(dict(slot=j,pairs=len(us)*len(vs),holds=len(holds),no_parallel=len(legal),triples=triples))
        raise HaveGraph()
    with patch.object(decisions,'grip_path',watch):
        try:reader.chains(**c)
        except HaveGraph:pass
    return counts

result={}
for i,case in enumerate(TEST):
    result[case[0]]=edges(config(case,76930+i))
    print(case[0],result[case[0]][:1])
(HERE/f'graph{VER}.json').write_text(json.dumps(result,indent=1))

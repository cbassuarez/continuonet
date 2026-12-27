"""Transfer full/reference and deployed signed bytes to a different set of ordinary rolls."""
import sys,json
from pathlib import Path
from collections import Counter
from functools import lru_cache
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from played import earlier,load,write,sha,pan,cells,coverage,delta
import draw64

def run():
    spec=earlier.init('064')
    from r064 import law64
    models=load()
    @lru_cache(2048)
    def reference(x):
        return tuple(law64.network(models['full'],x))
    rows={}
    sums=Counter()
    for (idx,arm,cfg),candidate in zip(draw64.jobs('draw3'),draw64.get('064','draw3'),strict=True):
        if 'roll'not in candidate['trace']:continue
        with patch.object(law64,'forecast',reference):
            r=json.loads(pan.encode(pan.capture(cfg)))
        assert 'error'not in r and not r['issues']and not candidate['issues']
        coverage(r)
        coverage(candidate)
        def lead(c):return [(s['event'],t,m)for s,f in cells(c)for t,m in zip(f['times'],f['pitches'],strict=True)]
        def partners(c):return [(s['event'],t,m)for s,f in cells(c)for t,m in f['extra62']]
        a=lead(r);b=lead(candidate)
        same=[x[:2]for x in a]==[x[:2]for x in b]
        item=delta(r,candidate)
        item.update(groups=len(b),changedLeads=sum(m!=n for m,n in zip(a,b))if same else 0,
            timing=not same,groupsChanged=partners(r)!=partners(candidate),targets=r['real']!=candidate['real'],
            outside=r['prior']!=candidate['prior'],support=r['support']!=candidate['support'],
            ending=r['trace'].get('ending')!=candidate['trace'].get('ending'),missing='roll'not in r['trace'])
        sums.update(item)
        rows[str(idx)+'-'+arm]=dict(byte=candidate['raw'],full=r['raw'],checks=item)
        if len(rows)%10==0:print(len(rows),sums['midi'],flush=True)
    result=dict(archive=spec['after_sha256'],study=sha(D.parent/'move/draw3.json'),method=sha(Path(__file__)),cases=rows,summary=sums)
    write(D/'plate.json',result)
    print(len(rows),sums)
if __name__=='__main__':run()

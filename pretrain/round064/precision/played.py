"""Hold input, reader and RNG constant. Change the representation of the motion fit only."""
from pathlib import Path
from unittest.mock import patch
from functools import lru_cache
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from train import load,sha,write,law,names
# Release the script name for the player’s own train.py.
del sys.modules["train"]
sys.path.remove(str(D))
sys.path.insert(0,str(D.parent/'move'))
from capture64 import earlier,pan
from motion.audit import delta,coverage
from describe64 import cells
def run():
    study=json.loads((D.parent/'takes.json').read_bytes())
    spec=earlier.init('064')
    from r064 import law64
    assert spec['checkpoint']==study['checkpoint']
    seedfile=D.parents[2]/'local/round064'/('takes-'+spec['source'])/'source.json'
    source=json.loads(seedfile.read_bytes())['takes']
    models=load()
    sums={key:Counter()for key in names}
    out={}
    original=law64.forecast
    def prepare(w):
        @lru_cache(1024)
        def forecast(x):
            return tuple(law64.network(w,x))
        return forecast
    for name,take in source.items():
        tests={}
        cfg=take['config']
        for key in names:
            with patch.object(law64,'forecast',prepare(models[key])):
                r=json.loads(pan.encode(pan.capture(cfg)))
            assert law64.forecast is original
            assert 'error'not in r and not r['issues']
            coverage(r)
            if key=='byte':assert r['raw']==study['cases'][name]['sha256']
            tests[key]=r
        baseline=tests['full']
        def summary(r):
            return [(s['event'],t,m)for s,f in cells(r)for t,m in zip(f['times'],f['pitches'],strict=True)]
        def extra(r):return [(s['event'],t,m)for s,f in cells(r)for t,m in f['extra62']]
        ref=summary(baseline)
        out[name]={}
        for k,row in tests.items():
            p=summary(row)
            z=delta(baseline,row)
            left=baseline['trace'].get('ending')
            right=row['trace'].get('ending')
            z.update(extrasChanged=extra(row)!=extra(baseline),
                  resolution=baseline['real']!=row['real'],ending=(left or{}).get('mode')!=(right or{}).get('mode'),
                  rollout='roll'not in row['trace'],trace=baseline['prior']!=row['prior'],
                  slots=baseline['support']!=row['support'])
            times=[x[:2]for x in ref]==[x[:2]for x in p]
            z['differentTicks']=not times
            z['changedLeads']=sum(x!=y for x,y in zip(ref,p))if times else 0
            sums[k].update(z)
            out[name][k]=dict(midi=row['raw'],checks=z,groups=len(p),support=row['support'])
        assert len({r['raw'] for r in tests.values()})==1 or not name.endswith('circle')
        print(name,[(k,r['checks']['changedLeads'])for k,r in out[name].items() if r['checks']['midi']],flush=True)
    result=dict(checkpoint=spec['checkpoint'],inputs=sha(seedfile),weights=sha(D/'training.json'),sums=sums,cases=out)
    write(D/'contacts.json',result)
if __name__=='__main__':run()

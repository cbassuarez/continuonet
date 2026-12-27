"""Measure all failures under the strictest prior contact constraint."""
from pathlib import Path
from unittest.mock import patch
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import pilot80 as pilot
from pilot80 import sixth80,sample
def test(depth):
    spec=sample.run.init('079')
    import resolve80 as trial
    from r022.cadence import worker,policy
    normal=worker.handle
    records=[];details=[];calls=[]
    def choose(job,respond,mode='learned',landings=None):
        p=normal(job,respond,mode,landings)
        if mode!='learned':return p
        audit=p['r022_cadence']
        q=trial.retry(p,job,respond,policy.requests(landings),audit,sixth80.approach,depth)
        calls.append(audit.get('sixth80'))
        return dict(q,r022_cadence=audit)
    with patch.object(worker,'handle',choose):
        for f,c,d in sample.inputs('sixth'):
            calls.clear()
            y=sample.capture(c,d,f)
            details.append(calls[:])
            records.append(dict(family=f,score=c,degree=d,reading=y))
            if len(records)%20==0:print(len(records),flush=True)
    stats=pilot.assess(records)
    print(stats)
    print(Counter(v[0]for w in details if w and w[0]for v in w[0]['declines']))
    sample.run.write(pilot.L/f'resolve{depth}.json.gz',dict(summary=stats,rows=records,logs=details,
        archive=spec['after_sha256'],src=sample.pan.sha(Path(trial.__file__).read_bytes())))
if __name__=='__main__':test(int(sys.argv[1]))

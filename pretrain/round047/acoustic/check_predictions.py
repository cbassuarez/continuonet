"""Evaluate the frozen predictors on all surviving transfer outcomes, without retuning."""
from pathlib import Path
from hashlib import sha256
import json,sys
from statistics import mean
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'predict'))
from residual47 import inspect,INPUTS
def read(f):return json.loads(f.read_bytes())
def digest(f):return sha256(f.read_bytes()).hexdigest()
source=read(D/'external.json')
seen={tuple(r['shape']) for r in read(D/'signals.json')['rows']}
assert source['checkpoint']==read(D.parent/'routes.json')['info']['checkpoint']
assert source['source']==digest(D.parents[2]/'local/round047/acoustic/external.json')
ref=read(D.parent/'transfer/results.json')['R047']['main']
assert [r['id'] for r in source['rows']]==['external-'+str(i) for i in ref['played']]
out=dict(source=digest(D/'external.json'),model=digest(D.parent/'predict/residual47.json'),rows=[])
groups={}
for r in source['rows']:
    assert tuple(r['shape']) not in seen
    row=dict(id=r['id'],observed=r['attack']['vsNext'],**inspect(r))
    out['rows'].append(row)
    groups.setdefault(tuple(r['shape']),[]).append(row)
out['shapes']=len(groups)
out['distinct_inputs']=len({tuple(r[k] for k in INPUTS) for r in source['rows']})
out['equal_shape_mae']={k:mean(mean(abs(r['db'][k]-r['observed']) for r in g) for g in groups.values())
                        for k in out['rows'][0]['db']}
print(out)
(D/'forecast.json').write_text(json.dumps(out,indent=1)+'\n')

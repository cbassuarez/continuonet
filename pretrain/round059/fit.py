"""Fit robust speed anchors to recorded alternations, once per performance gesture."""
from pathlib import Path
from hashlib import sha256
import json, zipfile
import numpy as np
D = Path(__file__).resolve().parent
parent = json.loads((D.parent/'round058/candidate.json').read_bytes())
archive = D.parents[1]/'local/round058'/(parent['source']+'.zip')
assert sha256(archive.read_bytes()).hexdigest()==parent['after_sha256']
with zipfile.ZipFile(archive) as z:
    raw = z.read('models/beats14.json')
data = {}
audit = {}
for school, layer in json.loads(raw).items():
    rows = layer['donors']
    if school=='continuo':
        assert {r['source'][0] for r in rows}=={1,2,3}
    med = np.asarray([np.median(r['gaps'])*1000 for r in rows])
    data[school] = {'ms':np.quantile(med,[.5,.25]).round(3).tolist()}
    audit[school] = dict(gestures=len(rows),sources=len(set(r['source'][0] for r in rows)),
                         gaps=sum(len(r['gaps']) for r in rows),**data[school])
(D/'pace59.json').write_text(json.dumps(data,indent=1)+'\n')
(D/'fit.json').write_text(json.dumps(dict(input=sha256(raw).hexdigest(),groups=audit),indent=1)+'\n')
print(audit)

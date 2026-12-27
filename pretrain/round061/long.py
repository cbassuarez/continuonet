"""Read the 240 R060 requests unchanged through the sealed reader. Compare each actual note."""
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round061'
sys.path.insert(0,str(D.parent/'round060/long'))
from audit import p,read,audit,aggregate,delta
spec=json.loads((D/'candidate.json').read_bytes())
root=L/spec['source']
parent=read('player-8c05a98e33df')[0]
assert parent['seal']==spec['parent']
p.check(root.with_suffix('.zip'),spec['after_sha256'])
p.init(root)
results=[];changes=[];loss=[];raw=[];before=[];after=[]
for j,(request,old) in enumerate(zip(p.jobs(),parent['rows'],strict=True)):
    i,arm,cfg=request
    sample=json.loads(p.encode(p.capture(cfg)))
    assert (i,arm)==(old['i'],old['arm']) and 'error' not in sample
    sample.update(i=i,arm=arm)
    raw.append(sample)
    r=audit(sample,raw[i*10])
    assert not r['issues'],r['issues']
    results.append(dict(status=sample['trace'].get('status','none'),**r))
    for key in ('roll','ending','link'):
        if key in old['trace'] and old['trace'][key]!=sample['trace'].get(key):
            loss.append([i,arm,key])
    a,b=delta(old,sample),delta(raw[i*10],sample)
    if a['midi']:
        changes.append(dict(index=i,arm=arm,delta=a,
                same_attacks=[(t,m,h)for t,u,m,h in p.keys(old['rows'])]==[(t,m,h)for t,u,m,h in p.keys(sample['rows'])],
                support=[old['support'],sample['support']]))
    for bank,item in [(before,old),(after,sample)]:
        bank.extend(min(left,right) for _,left,right in item['support'].values())
    if j%30==0:print(j,len(changes),flush=True)
def support(v):return dict(total=len(v),ok=sum(t>=80 for t in v))
data=dict(archive=spec['after_sha256'],baseline=spec['parent'],summary=aggregate(results),
          contacts=[support(before),support(after)],changed=changes,lost=loss)
print(data['contacts'],len(changes),loss)
(D/'long.json').write_text(json.dumps(data,indent=1)+'\n')
assert not loss and all(c['same_attacks']and not any(c['delta'][k]for k in ('lost_motion','lost_support','lost_prior','tempo','registration'))for c in changes)

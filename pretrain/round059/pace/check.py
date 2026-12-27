"""Constructed barriers and deterministic aggregate controls."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runs import candidates,runs,read,groups,D,digest
from analysis import weights,profile,cross
from strict import compare
def valid(seq):
    by=list(candidates([(k,t*1000,t*1000+170000) for k,t in seq],{0,4,7},16000))
    return list(map(len,by))
assert valid([(60,0),(64,16),(67,336)])==[3]
assert valid([(60,0),(64,15),(67,330)])==[1]
assert valid([(60,0),(64,20),(67,341)])==[2,1]
assert valid([(60,0),(64,20),(64,190),(67,260)])==[2,2]
assert valid([(60,0),(64,20),(66,50),(67,100)])==[2,1]
assert valid([(60,0),(64,20),(79,80)])==[2,1]
assert valid([(60,0),(64,20),(67,60),(64,120)])==[4]
r=json.loads((D/'results.json').read_bytes())
for k,h in r['sources'].items():assert digest(D/k if k!='observations.py' else D.parent/'contacts'/k)==h
parts=read()
allruns,total=runs(parts)
assert total==r['primary']['screen'] and cross(parts)==r['cross']
for k,v in groups(allruns).items():
    train=[x for x in v if x['tag'][0]<=3]
    held={str(w):[x for x in v if x['tag'][0]==w]for w in (4,5)}
    if train:assert abs(weights(train).sum()-1)<1.e-9
    if k in ('short','rise'):assert profile(train,held)==r['primary'][k]['shape']
    for w,rows in dict(train=train,**held).items():
        assert len(rows)==r['primary'][k][w]['runs']
        assert all(min(x['gaps'])>=16 and max(x['gaps'])<=320 for x in rows)
assert compare()==json.loads((D/'strict.json').read_bytes())
print('Verified timing cohorts, compact and melodic barriers, weights, profile and frozen strict checks')

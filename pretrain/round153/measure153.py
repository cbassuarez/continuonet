"""Literal motion at the keyboard, independent of requested section length."""
from pathlib import Path
import sys,json
from statistics import median
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit153 import D,P,L,digest,read,longest,groups

def distributions(windows):
    def runs(k,subset):
        a=[item['runs'][k]for item in subset]
        return dict(windows=len(a),actual=sum(item['lead'if k==0 else 'groups']for item in subset),
            exact=sum(n>0 for n,p,t in a),over3=sum(t>3000 for n,p,t in a),
            periods=dict(sorted(Counter(str(p)for n,p,t in a if n).items())),
            length=max([n for n,p,t in a]+[0]),longest=max([t for n,p,t in a]+[0]),
            totalMs=round(sum(t for n,p,t in a),3))
    whole={}
    for t,k in [('lead',0),('together',1)]:
        whole[t]=dict(all=runs(k,windows),extended=runs(k,[z for z in windows if z['ms']>=3000]))
    return dict(**whole,windows=len(windows),
        positions=dict(sorted(Counter(str(z['fingers'])for z in windows).items())),
        blocks=sum(z['blocks']for z in windows),brush=sum(z['spread']for z in windows),
        keyAttacks=sum(z['actual']for z in windows),changed=sum(bool(z['moves'])for z in windows),
        delay=[round(f(z['gap'][k]for z in windows),3) for k,f in enumerate([min,median,max])])

def summary(records):
    mode=Counter(x.get('mode')for x in records.values())
    out={}
    for kind in ('circle','fan','arc','wave'):
        if not mode[kind]:continue
        w=[z for row in records.values()for z in row.get('windows',())if z['mode']==kind]
        out[kind]=dict(played=mode[kind],**distributions(w))
    views=[x for x in records.values()if 'failed'not in x]
    return dict(requests=len(records),declined=sum(bool(x['requested'])and not x['mode']for x in views),
             noRequest=sum(not x['requested']for x in views),failed=len(records)-len(views),
             byMode=out,digest=digest(records))

def check():
    assert longest([1,2,3]*4)==(12,3,0)
    assert longest([11]+[1,2,3]*7+[1,2,4])==(23,3,1)
    assert longest([1,2,3]*3)==(0,0,-1)
    assert longest([1,2,3,2]*3)==(12,4,0)
    assert longest([1,2,3,4,3,2]*3)==(18,6,0)
    a=[(0,1,2,0),(50,1,3,0),(60,1,4,0),(61,1,3,0),(111,1,2,0)]
    assert groups(a,lambda x:960000*x)==[(0,(2,3,4)),(61,(2,3))]
    assert longest([(1,),(2,3),(3,)]*4)==(12,3,0)
    assert longest([(1,),(2,3),(3,)]*3+[(1,),(2,),(3,)])==(0,0,-1)

if __name__=='__main__':
    check()
    z={t:summary(read('152',t))for t in ['first','level']}
    x=D/'baseline.json'
    if x.exists():assert z==json.loads(x.read_bytes())
    else:x.write_text(json.dumps(z,indent=1,sort_keys=True)+'\n')
    for k,y in z['first']['byMode'].items():
        print(k,y['delay'],y['keyAttacks'],y['blocks'],y['together']['extended'])

"""Reconcile native paired studies, transitions, joins and playback with pinned sources."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,subprocess,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/('round'+v))for v in ('121','119','120','106')]
from compare121 import play,streams
from verify119 import ordinary,live,read,study,inspect,compare
from verify120 import compare as exposure
from hands120 import summarize
import sections106

def folder(v):return P/('round'+v)
def check(v,prior):
    d=folder(v)
    manifest=ordinary(d,folder(prior))
    data=play(v)
    assert read('sections',d)==data
    totals=Counter()
    for row in data['sections'].values():
        totals.update(row)
    assert totals['calls']==364 and not totals['failed']
    assert sum(row['n']for row in data['divisions'].values())==274
    assert all(not row['failed']for row in data['divisions'].values())
    assert read('controls',d)==compare(v)
    assert read('hands',d)==summarize('119',v)
    assert study(v)['digests']==study('119')['digests']
    if (d/'styles.json').exists():
        assert read('styles',d)==inspect(v)
        assert read('responses',d)==study(v)
    if v!='122':
        r=read('history',d)
        assert r['archive']==manifest['after_sha256']and r['unchanged']==16 and r['rejects']==4
    if (d/'returns.json').exists():
        assert read('returns',d)==json.loads(json.dumps(streams(v)))
    if (d/'retry.json').exists():
        subprocess.run([sys.executable,'-IB',P/'round123/retry123.py',v,'--check'],check=True)
    a=exposure(v)
    print(v,dict(totals),'acoustic test',a['rows'],a['contacts'],a['same'],flush=True)
    return totals
def matches(a,b):
    totals=Counter()
    for g in ('dev','fresh','draw','off'):
        for x,y in zip(sections106.read(a,g),sections106.read(b,g),strict=True):
            assert x[:2]==y[:2]
            for k in ('wanted','played','sounded','midi'):
                totals[k]+=x[-1].get(k)!=y[-1].get(k)
    return totals
def main():
    result={}
    for v,prior in [('121','120'),('122','121'),('123','122'),('125','123')]:
        result[v]=check(v,prior)
    old=L/'round122/import/speaking.py'
    assert sha256(old.read_bytes()).hexdigest()=='2b0b757d0186f0eb61214a3946b1d7e7a423b04c9e0e63ae5794ab0b139282ad'
    assert result['125']['played']==result['121']['played']>result['123']['played']
    a=matches('121','125')
    assert all(a[k]==0 for k in ('wanted','played','sounded'))
    print('section differences',dict(a))
    print('R122 live',dict(live(folder('122'),folder('119'),L/'round122')))
if __name__=='__main__':main()

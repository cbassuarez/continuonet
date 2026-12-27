"""Recompute the historical fits and protect separation from the declined transfer."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,zipfile
import numpy as np
D=Path(__file__).resolve().parent
C=D/'dance'
L=D.parents[1]/'local/round070'
sys.path[:0]=[str(C),str(D/'hand')]
import train70 as t
import panel70
def get(k):return json.loads((D/k).read_bytes())
def sha(p):return sha256(p.read_bytes()).hexdigest()
def audit():
    seal=get('candidate.json')
    old=get('../round069/candidate.json')
    assert seal['parent']==old['after_sha256']==sha(L.parent/'round069'/(old['source']+'.zip'))
    archive=L/(seal['source']+'.zip')
    assert sha(archive)==seal['after_sha256']
    with zipfile.ZipFile(archive)as z:
        manifest=json.loads(z.read('r070/manifest.json'))
        assert manifest['sha256']==seal['checkpoint']
        for key,digest in manifest['files'].items():
            assert sha256(z.read(key)).hexdigest()==digest==sha(L/seal['source']/key)
    for name in ('inventory','results','copies','transfer','precision'):
        record=get('dance/'+name+'.json')
        root=D.parent if name in ('inventory','transfer')else C
        for k,pin in record['pins'].items():assert sha(root/k)==pin,(name,k)
    evidence=t.f.load()
    data={k:dict(composer=v['composer'],r=[r for r in v['observations']if r['gap']==4])
          for k,v in evidence.items()if v['panel']=='keys'and v['meter']=='3/4'}
    law=get('phrase70.json')
    assert set(data)==set(law['sources']) and len(data)==7
    assert all('creativecommons.org/publicdomain/'in v['license']for v in law['sources'].values())
    co=t.params(data,list(data))
    assert all(law[k]==v for k,v in t.quantize(co['delta']).items())
    precision=get('dance/precision.json')
    np.testing.assert_allclose(co['delta'],precision['coef'],atol=1.e-12,rtol=0.)
    results=get('dance/results.json')['meters']
    for scheme in ('work','composer'):
        arms=precision['folds'][scheme]
        assert len(arms['folds'])==7
        for k,row in arms['folds'].items():
            keep=[j for j in data if j!=k and (scheme=='work'or data[j]['composer']!=data[k]['composer'])]
            assert sorted(keep)==sorted(row['training'])
            fitted=t.loss(data,k,t.params(data,keep))
            for name,v in row['scores'].items():
                np.testing.assert_allclose(fitted['scores'][name],v,rtol=0,atol=1.e-11)
            assert fitted['pulses']==row['pulses']
    a,b=[results[meter]['main']for meter in ('3/4','6/8')]
    assert (a['composers'],a['pulses'],b['composers'],b['pulses'])==(6,1119,1,732)
    assert a['tests']['matched_recent']['wins']==[6,6] and a['mean']['title'][0]>a['mean']['matched'][0]
    sensitivity=get('dance/copies.json')['meters']['3/4']['summary']
    assert sensitivity['literal']['wins']==[6,6] and sensitivity['first']['wins'][0]==2
    external=get('dance/transfer.json')
    assert external['inspected']==154 and external['records']==sha(L/'dance/transfer.json')
    e=external['meters']['3/4']['all']
    assert e['composers']['pulses']==261 and sum(len(v)for v in e['movements'].values())==11
    assert e['composers']['wins']['recent']==[3,3]
    q=e['composers']['scores']
    assert q['copy90'][0]<q['matched'][0]<q['displaced'][0]
    screens=get('hand/probes.json')
    counts=Counter()
    assert screens['archive']==seal['after_sha256']
    for group,screen in screens['panels'].items():
        a,b=[panel70.get(v,group)for v in ('069','070')]
        assert len(a)==len(b)==32
        assert sum(x['raw']!=y['raw']for x,y in zip(a,b))==screen['counts']['changed']
        counts.update(screen['counts'])
    assert [counts[k] for k in ('calls','changed','prefix','lost_motion','ending')]==[128,13,2,1,1]
    print('R070 checked',len(data),'works, 14 fits, 11 external movements, rejected hand transfer')
if __name__=='__main__':audit()

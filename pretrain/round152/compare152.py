"""Compare the lower keys, obligations, preceding hands and actual arrivals."""
from collections import Counter
from pathlib import Path
from statistics import median
import gzip,json,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/'round148'),str(P/'round143')]
from compare148 import compare,summarize
from retained143 import read,jobs,digest

def analyze(tag,base,rows):
    z=compare(base,rows)
    altered=[]
    for name,b in rows.items():
        a=base[name]
        if a['midi']==b['midi']:continue
        assert b['actual'] and b['log']['selected']and not b['faults']and not b['wrong']and b['third']
        assert b['quality']==(4 if b['degree']=='V'else 3)
        altered.append(name)
        if a['prefix']!=b['prefix']:
            h=b['log']['continued149']
            assert h['tick']<h['original']<=h['join']<h['end']
            assert b['common']==[[h['tick'],h['end'],h['pitch'],2]]
        if b.get('renewed'):
            m,t,u,x=b['renewed']
            assert t<u<x and b['common']==[[t,u,m,2]]
        if b.get('depart'):assert b['retakes']>0
    assert not z['lost']and set(z['others'])<={'prefix'}and z['weakRiseMs']<=200.01
    if tag=='guard':assert not z['count']
    z['complete']=Counter(y['degree']for y in rows.values()if y.get('actual'))
    z['contactCount']=sum(r['total']for r in rows.values())
    z['departure']=sum(bool(y.get('depart'))for y in rows.values())
    z['performed']=digest({n:y['keys']for n,y in rows.items()})
    z['new']=altered
    return z

def result():
    info={}
    for tag in ('transfer','later','further','guard','unseen'):
        base=read(148,tag)
        test=list(jobs(tag))
        assert len(test)==len(base) and {n for n,c,w in test}==base.keys()
        z=info[tag]=dict(requests=len(test),inputs=digest(test),before=sum(bool(y.get('actual'))for y in base.values()))
        if tag in ('transfer','later','further'):
            d=json.loads(gzip.decompress((L/'round149'/f'148-{tag}.json.gz').read_bytes()))
            assert d['source']==json.loads((P/'round148/candidate.json').read_bytes())['after_sha256']
            assert set(d['rows'])=={n for n,y in base.items()if not y['actual']or y['log']}
            for n,y in d['rows'].items():assert y['parent']==base[n]['midi']
            z['finalCheck']=Counter(y['checks'][-1]for y in d['rows'].values())
        old=base
        for v in ([152]if tag=='unseen'else [149,150,151,152]):
            rows=read(v,tag)
            item=z[str(v)]=analyze(tag,base,rows)
            against=compare(old,rows)
            assert not against['lost'] and set(against['others'])<={'prefix'}
            item['fromPrevious']=against
            if tag=='unseen':
                assert len(test)==192
                item['byFamily']={}
                for i in ('0','1','2','3'):
                    def sub(r):return {n:y for n,y in r.items()if n.startswith(i+'-')}
                    assert len(sub(base))==48
                    item['byFamily'][i]=compare(sub(base),sub(rows))
            old=rows
    return info

if __name__=='__main__':
    for tag,d in result().items():
        row=d['152']
        print(tag,d['before'],row['complete'],row['gained'],row['lost'],row['departure'],row['others'])

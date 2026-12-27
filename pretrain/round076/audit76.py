"""Keep physical joint sonority separate from the three directed voices."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(D))
import panel76 as a
def rows(v):
    for k in a.KEYS:
        p=PRE.parent/'local/round076'/f'{v}-{k}-0-6.json'
        data=json.loads(p.read_bytes())
        assert data['script']==a.pan.sha((D/'panel76.py').read_bytes())
        assert data['plan']==a.pan.sha((D/'PANEL.md').read_bytes())
        assert data['source']==json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['checkpoint']
        assert data['counts']==a.counts(data['records'])
        for (c,d),r in zip(a.sample(k),data['records'],strict=True):
            assert (r['cfg'],r['degree'])==(c,d)
            yield r
def summary(v):
    output=list(rows(v))
    assert len(output)==288
    checks=defaultdict(Counter);fail=[];detail=defaultdict(Counter)
    for r in output:
        assert 'refusal' not in r
        for s in r['targets']:
            c=r['cfg']; role=s['role'];landing=s['new'];old=s['old']
            attrs=dict(n=1,degree=s['local'],chord=s['chord'],directed=s['directed'],held=s['held']==1,
                       joint80=min(landing['grip'],old['grip'])>=80,early=landing['early']==[True,False],
                       third=landing['third']>0,mixed=landing['other']>0,ornaments=bool(landing['inside']),
                       approach=bool(old['inside']),fault=bool(s['destination']['faults']))
            checks[role].update(attrs)
            detail[role+' '+r['degree']].update(attrs)
            if not s['chord'] or not attrs['joint80']or attrs['fault']:
                fail.append(dict(seed=c['seed'],key=c['key'],meter=c['meter'],degree=r['degree'],role=role,
                   directed=s['directed'],held=s['held'],local=s['local'],joint=[old['grip'],landing['grip']],
                   faults=s['destination']['faults']))
    assert all(r['n']==r['degree']==r['early']==r['third']==144 and not r['mixed']for r in checks.values())
    return dict(readings=a.counts(output),positions=checks,thirds=detail,incomplete=fail,
                archive=json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256'])
def compare(v):
    outputs=Counter()
    for a0,b in zip(rows('075'),rows(v),strict=True):
        assert a0['cfg']==b['cfg']and a0['degree']==b['degree']
        if a0['raw']==b['raw']:
            assert a0==b
            outputs['same']+=1;continue
        assert b['cfg']['passes']==1 and len(b['targets'])==1
        a1,b1=a0['targets'][0],b['targets'][0]
        if not a1['directed']:
            assert b1['directed']and b1['chord']
            outputs['corrected']+=1
        else:
            assert a1['old']==b1['old'] and a1['shape']==b1['shape']
            outputs['ending']+=1
    return outputs
def report(versions):
    return {v:dict(**summary(v),versus075=compare(v)) for v in versions}
if __name__=='__main__':
    result=report(sys.argv[1:])
    for v,r in result.items():
        print(v,r['versus075'],[(k,q['ornaments'],q['chord'],q['joint80'],q['fault'])for k,q in r['positions'].items()])
    (D/'panel.json').write_text(json.dumps(result,indent=1)+'\n')

"""Explicit omission, incompatible meter, instruments, and the pickup over a streamed join."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round115')]
from panel119 import examples,detail,run,save,L
from meter115 import notation,joined,scores
def tests():
    for k,c in examples():
        if k.split('-')[0]not in ('G2','Dm5','F7','Am7')or k.endswith('air'):continue
        for label,kwargs in [('zero',dict(florid=0)),('light',dict(light=list(range(8)))),
            ('fixed',dict(rh_options=dict(omit=list(range(8))))),('instrument',dict(instrument='organ')),
            ('masked',dict(light=[2,4,5])),('meter',dict(style='chaconne'if c['style']=='sicilienne'else'sicilienne'))]:
            yield k+'-'+label,dict(c,**kwargs)
def capture(v):
    spec=run.init(v)
    import reader
    out=dict(checkpoint=spec['checkpoint'],cases={},notation=notation(),upbeat={})
    for k,c in tests():
        p=reader.chains(**c)
        data=detail(p,c)
        forbid=set(p['round024']['allocation']['fixed'])
        for key in ('marks','touch','lines'):
            assert all(row[0]not in forbid for row in data[key])
        out['cases'][k]=data
    for n,c in scores():
        if n=='control':continue
        if n=='triple':c=dict(c,style='chaconne')
        out['upbeat'][n]=joined(c,3)
    save(L/(v+'-controls.json'),out)
def compare(v):
    data=[]
    for label in ('117',v):
        z=json.loads((L/(label+'-controls.json')).read_bytes())
        assert z['checkpoint']==json.loads((D.parent/('round'+label)/'candidate.json').read_bytes())['checkpoint']
        data.append(z)
    a,b=data
    assert a['notation']==b['notation']and set(a['cases'])==set(b['cases'])==set(dict(tests()))
    total=Counter()
    for k,r in b['cases'].items():
        label=k.split('-')[-1]
        changed=a['cases'][k]['midi']!=r['midi']
        assert a['cases'][k]['figures']==r['figures']
        if label in ('zero','light','fixed','meter'):
            assert not changed and not r['lines']and not r['touch'] and not r['marks'],k
        total[label]+=1;total[label+'Changed']+=changed
    out=dict(checkpoint=b['checkpoint'],notation=b['notation'],controls=total,upbeat=b['upbeat'])
    return out
if __name__=='__main__':
    v=sys.argv[1]
    if len(sys.argv)==2:capture(v)
    else:
        p=compare(v);print(p['controls'])
        save(D.parent/('round'+v)/'controls.json',p)

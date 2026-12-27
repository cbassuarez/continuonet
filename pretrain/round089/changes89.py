"""Pair every inherited performance. Attribute audible changes to returned keys."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parent;L=PRE.parent/'local'
sys.path.insert(0,str(PRE/'round086'))
from inspect86 import returns

def read(v):
    f=PRE/('round'+v)
    raw=(L/f.name/'regression.jsonl').read_bytes()
    tests=json.loads((f/'regression.json').read_bytes())
    assert tests['archive']==json.loads((f/'candidate.json').read_bytes())['after_sha256']
    jobs=list(map(json.loads,raw.splitlines()))
    assert len(jobs)==len(tests['jobs'])==400
    for row,q in zip(jobs,tests['jobs'],strict=True):
        assert row['midi']==q['midi'] and not row['bad'] and not q['bad']
    return sha256(raw).hexdigest(),tests['jobs'],jobs

def diff(v):
    prior,baseline,old=read('085')
    now,panel,new=read(v)
    rows=[];total=Counter()
    for j,(a,b,ref,test) in enumerate(zip(old,new,baseline,panel,strict=True)):
        assert ref['case']==test['case']
        assert a['bass']==b['bass']and set(a['holds'])<=set(b['holds'])
        assert all(r in b['marks']for r in a['marks'])
        total['jobs']+=1
        total['holds']+=len(b['holds']);total['motions']+=len(b['marks'])
        total['pickup']+=bool(b['flight'])
        total['lostPickup']+=a['flight']and not b['flight']
        total['lostEnd']+=bool(a['end'])and not b['end']
        total['addedEnd']+=bool(b['end'])and not a['end']
        if a['midi']==b['midi']:
            total['same']+=1
            assert a['hands']==b['hands']and a['acts']==b['acts']
            continue
        r=sorted(returns(b)-returns(a))
        total['newReturn']+=bool(r)
        total['other']+=int(not r)
        flag=[k for k in ('written','grip','flight','end','tempo')if a[k]!=b[k]]
        total.update(flag)
        rows.append(dict(job=j,name=test['case'],before=a['midi'],after=b['midi'],returns=r,changed=flag))
    return dict(source=prior,now=now,total=total,rows=rows)

def cminor():
    prior,tests,a=read('079')
    new,_,b=read('085')
    jobs=[j for j,(x,y)in enumerate(zip(a,b))if x['midi']!=y['midi']]
    assert [tests[j]['case']for j in jobs]==['controls-10']
    j=jobs[0];x,y=a[j],b[j]
    def notes(d):return sorted((round(960*r['on']),round(960*r['end']),r['m'],r['hand'])for r in d['acts'])
    assert all(x[k]==y[k]for k in ('tempo','bass','grip'))
    assert all(t==r for t,r in zip([n for n in x['hands']if n['tick']<3840 or n['track']!=2],
                                    [n for n in y['hands']if n['tick']<3840 or n['track']!=2],strict=True))
    left=sorted(set(notes(x))-set(notes(y)));right=sorted(set(notes(y))-set(notes(x)))
    trill=[(a,m)for a,u,m,h in notes(x)if 3840<=a<5760 and m in (75,77)]
    assert len(trill)==9 and trill==[(a,m)for a,u,m,h in notes(y)if 3840<=a<5760 and m in (75,77)]
    return dict(source=prior,now=new,removed=left,added=right,trill=trill)
if __name__=='__main__':
    proof=cminor()
    (D/'control.json').write_text(json.dumps(proof,indent=1)+'\n')
    print(proof['removed'],proof['added'])
    for version in sys.argv[1:]:
        doc=diff(version)
        print(version,doc['total'])
        (PRE/('round'+version)/'changes89.json').write_text(json.dumps(doc,indent=1)+'\n')

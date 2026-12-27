"""Trace a one-input disagreement and check the exact browser signature at all 64 seeds."""
from pathlib import Path
import json,sys
from unittest.mock import patch
from copy import copy
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path[:0]=[str(PRE/'round071/hand'),str(PRE/'round073/hand')]
from batch71 import earlier,spec,capture,pan
from transfer71 import cases
from transfer73 import data
def alternatives(cfg):
    assert cfg['text'].count('A2:# ')==1
    return dict(cfg,text=cfg['text'].replace('A2:# ','A2:#3 '),meter=3)
def run(c):
    import reader,keyaudit,substitution15
    p=reader.chains(**c)
    raw=reader.verified24(p);dec=keyaudit.decode(raw)
    assert keyaudit.scan(*dec)['passed']and substitution15.verify(*dec,p['fingering']['assignments'])
    assert p['structure'][7]['degrees'][3]==1
    return dict(midi=pan.sha(raw),keys=len(dec[0]),hands=pan.fp(p['fingering']['assignments']),
                clock=pan.fp(dec[1]),wrote=p['structure'][7]['text'],response=p['round024'].get('response71'))
def experiment():
    earlier.init('075')
    import mr09,choice20
    cfg=dict(cases('key'))['748258']
    seen=[];queries=[]
    desc,check=choice20.descriptor,mr09._permissible
    def normalized(*a,**kw):
        if len(a)>6 and a[-1]=='#':
            changed=a[:-1]+('#3',)
            u,v=desc(*a,**kw)[0],desc(*changed,**kw)[0]
            assert u[:-1]==v[:-1] and not u[-1]and v[-1]
            seen.append(len(u)-1)
            a=changed
        return desc(*a,**kw)
    def allow(c,s,*args):
        if s.text=='#':
            s=copy(s);s.text='#3';queries.append(1)
        return check(c,s,*args)
    plain=run(cfg)
    full=run(alternatives(cfg))
    with patch.object(mr09,'_permissible',allow):a=run(cfg)
    with patch.object(choice20,'descriptor',normalized):b=run(cfg)
    assert a==plain and a['midi']!=b['midi']and dict(b,wrote='#3')==full
    out=dict(archive=spec('075')['after_sha256'],plain=plain,full=full,ornament=b,allowed=a,
             descriptor=sorted(set(seen)),observations=len(seen),exceptions=len(queries))
    assert seen
    (D/'diagnostic.json').write_text(json.dumps(out,indent=1)+'\n')
    print(plain['keys'],full['keys'],len(seen),len(queries))
def verify(ver):
    earlier.init(ver)
    import choice20,reader
    from r073.notation73 import prediction
    for sym in ('#','n','b'):
        assert prediction(sym)==sym+'3'and prediction(sym+'3')==sym+'3'
        assert choice20.descriptor(63,38,1,None,3,True,sym)==choice20.descriptor(63,38,1,None,3,True,sym+'3')
    entries=[]
    prior=data('073','key')
    for (tag,c),old in zip(cases('key'),prior,strict=True):
        a=run(c);b=run(alternatives(c))
        assert a['wrote']=='#'and dict(a,wrote='#3')==b,tag
        assert a['midi']==old['raw'],tag
        entries.append(dict(seed=c['seed'],midi=a['midi'],keys=a['keys'],hands=a['hands']))
        if not len(entries)%8:print(ver,len(entries),flush=True)
    assert len(entries)==64
    out=dict(archive=spec(ver)['after_sha256'],previous=spec('073')['after_sha256'],entries=entries)
    (PRE/('round'+ver)/'spelling.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='075':experiment()
    else:verify(sys.argv[1])

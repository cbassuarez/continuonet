"""Rebuild the attached reader and check the native and browser evidence."""
import sys,json,math
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path[:0]=[str(D),str(PRE/'round095')]
from verify95 import rebuild
from panel104 import run,L,adapter
from audit104 import counts,ceilings
def load(name):return json.loads((D/(name+'.json')).read_bytes())
def verify():
    p=rebuild('104')
    spec=run.init('104')
    import reader
    assert reader.chains is reader.round104
    assert Path(reader.__file__).parent==p
    route=load('routes')
    current=load('takes')
    control=load('before')
    proof=load('fresh')
    sound=load('sound')
    data=load('audit')
    assert data==dict(archive=spec['after_sha256'],transport=adapter()[1],**counts(),fixed=ceilings())
    assert route['info']['transportBridge']==adapter()[1]
    assert route['info']['session']==proof['session']==sound['session']
    assert route['info']['checkpoint']==spec['checkpoint']==current['checkpoint']==sound['checkpoint']==proof['checkpoint']
    assert not proof['errors'] and proof['codecMs']<2.501
    assert len(proof['observed'])==len(current['cases'])==len(sound['windows'])==6 and route['count']==506
    assert control['checkpoint']==json.loads((PRE/'round095/candidate.json').read_text())['checkpoint']
    n=keys=0
    for ident,r in current['cases'].items():
        check=proof['observed'][r['label']]
        assert check['fixed'] and check['identical'] and check['hit']['midi']==r['sha256']
        assert check['hit']['notes']==r['contacts'] and check['maxSeconds']<1e-8
        n+=r['contacts']
        baseline=control['cases'][ident]
        assert baseline['sha256']==r.get('source',r['sha256'])
        window,=[x for x in sound['windows']if x['name']==r['label']]
        assert window['early']['rms']<1e-5
        if 'witness'not in r:
            assert window['whole']['rms']<1e-5 and r['contacts']==baseline['contacts'];continue
        assert r['contacts']==baseline['contacts']+2 and len(check['struck'])==3
        assert len(window['audible'])==2 and min(v['rms']for v in window['audible'])>1e-4
        for a,b in zip(r['witness'],check['struck'],strict=True):
            keys+=1
            assert len(a)==len(b)==4 and all(abs(v-w)<1e-7 for v,w in zip(a,b))
    assert keys==15
    for name,row in sound['files'].items():
        assert sha256((L/(name+'.wav')).read_bytes()).hexdigest()==row['sha256']
    for tag in ['accepted','regression']:
        assert load(tag)['archive']==spec['after_sha256']
    assert load('regression')['summary']['bad']==0 and load('regression')['summary']['calls']==400
    assert load('accepted')['native']==185 and load('accepted')['bridge']==220
    guard=load('guard')
    assert guard['checkpoint']==spec['checkpoint'] and len(guard['tests'])==2
    assert guard['crowded']=='crowding or competing onset'
    for r in guard['tests']:
        assert r['neutral']!=r['projected'] and r['damage']
        assert all(type(v)is list for v in r['masks'].values())
        assert all(r['event']not in r['masks'][k]for k in ('light','rest'))
    print('verified',p.name,n,'scheduled contacts,',keys,'individual keys,',route['count'],'local links')
if __name__=='__main__':verify()

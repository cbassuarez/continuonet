"""Rebuild and compare the sealed reader, live payload, hands, transfer controls and sound."""
import sys,hashlib,json,gzip
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round106'),str(D.parent/'round095')]
from report110 import one,load,pan,run
from sections106 import read
from panel104 import adapter
from verify95 import rebuild
def get(k):return json.loads((D/(k+'.json')).read_bytes())
def check():
    p=rebuild('110')
    spec=run.init('110')
    import reader
    from r110 import prefix110 as prefix
    assert Path(reader.__file__).parent==p and reader.chains is reader.round110
    weights=prefix.weights()
    n=sum(m.size for m in weights.values())
    assert n==8320
    assert get('causal')['archive']==get('history')['archive']==get('sections')['archive']==spec['after_sha256']
    r=get('regression')
    assert r['archive']==get('accepted')['archive']==spec['after_sha256']
    assert r['summary']['bad']==0 and r['summary']['calls']==400
    assert get('accepted')['native']==185 and get('accepted')['bridge']==220
    assert all(one(k)==v for k,v in get('decisions').items())
    old=load('107','common','old');new=load('110','common','byte')
    count=Counter();changes=[]
    for k,x in old.items():
        y=new[k]
        assert x['voices']==y['voices'] and x['tonus']==y['tonus']
        assert [(a,m,h)for a,b,m,h in x['notes']if h!=2]==[(a,m,h)for a,b,m,h in y['notes']if h!=2]
        for a,b in zip(x['cadence'],y['cadence'],strict=True):
            count['cadences']+=1
            if a==b:continue
            count['contacts']+=1
            attacks=lambda s:Counter((m,h)for _,_,m,h in s['notes'])
            if attacks(a)!=attacks(b):changes.append([k,a['kind'],a['i']])
    assert changes==[['119-0','authentic',7]]
    controls={}
    for g in ('dev','fresh','draw','off'):
        tally=Counter()
        for (k,c,a),(h,t,b)in zip(read('107',g),read('110',g),strict=True):
            assert (k,c)==(h,t) and not b.get('failed')
            assert a['played']==b['played']
            if a['played']:assert a['midi']==b['midi']
            if not c['florid']:assert a['midi']==b['midi']
            tally['old']+=bool(a['played']);tally['changed']+=a['midi']!=b['midi']
            tally['cases']+=1;tally['inside']+=len(b['around'])
        controls[g]=tally
    routes=get('routes')
    takes=get('takes')
    live=get('fresh')
    sound=get('sound')
    assert routes['info']['session']==live['session']==sound['session']
    assert adapter()[1]==routes['info']['transportBridge']==get('history')['adapter']
    assert spec['checkpoint']==takes['checkpoint']==sound['checkpoint']==live['checkpoint']
    assert routes['count']==519 and not live['errors'] and live['codecMs']<2.501
    checked=Counter()
    for k,r in takes['cases'].items():
        z=live['observed'][r['label']]
        assert z['fixed']and z['identical']and z['hit']['midi']==r['sha256']
        assert z['hit']['notes']==r['contacts']and z['maxSeconds']<1e-8
        if r.get('witness'):assert len(r['witness'])==len(z['struck'])
        checked['notes']+=r['contacts'];checked['keyboard']+=len(z.get('struck',[]))
    for item in sound['windows']:
        if 'check'in item:assert item['check']['rms']<1e-5
        else:assert min(item[k]['rms']for k in ('played','localChange'))>.0002
    for name,r in sound['files'].items():
        assert hashlib.sha256((L/(name+'.wav')).read_bytes()).hexdigest()==r['sha256']
    assert sound['native']['heard']['rms']>.0002
    result=dict(archive=spec['after_sha256'],added=n,sections=controls,browser=checked,
        cadencesInChangedReadings=count,changedPitches=changes)
    (D/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result)
if __name__=='__main__':check()

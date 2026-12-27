"""Record the two failures of the first trial, and require their corrections on the shared reader."""
import sys,json,hashlib
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
L=D.parents[1]/'local'
sys.path[:0]=[str(P/k)for k in ('round113','round106','round104','round095')]
from verify95 import rebuild
from report113 import all_reports,load,save,pan
from sections106 import read,run
from panel104 import adapter
def get(v,tag):return json.loads((P/('round'+v)/(tag+'.json')).read_bytes())
def browser(v,expected):
    checkpoint=get(v,'candidate')['checkpoint']
    live=get(v,'fresh')
    route=get(v,'routes')
    sound=get(v,'sound')
    takes=get(v,'takes')
    assert route['info']['session']==live['session']==sound['session']
    assert adapter()[1]==route['info']['transportBridge']==get(v,'history')['adapter']
    assert checkpoint==takes['checkpoint']==sound['checkpoint']==live['checkpoint']
    assert route['count']==expected and not live['errors'] and live['codecMs']<2.501
    count=Counter()
    for ident,r in takes['cases'].items():
        z=live['observed'][r['label']]
        assert z['fixed']and z['identical']and z['hit']['midi']==r['sha256']
        assert z['hit']['notes']==r['contacts']and z['maxSeconds']<1e-8
        assert len(r.get('witness',[]))==len(z.get('struck',[]))
        if r.get('witness'):
            assert len(r['witness'])==len(r['passage'])
            assert r['grips']==get(v,'before')['cases'][ident]['grips']
        count.update(dict(notes=r['contacts'],keyboard=len(z.get('struck',[])),cases=1))
    for row in sound['windows']:
        if row['label']=='control':assert row['check']['rms']<.00001
        else:assert min(row[k]['rms']for k in ('played','removed'))>.0002
    for name,r in sound['files'].items():
        assert hashlib.sha256((L/('round'+v)/(name+'.wav')).read_bytes()).hexdigest()==r['sha256']
    return dict(count,links=expected,session=live['session'])
def panels(v):
    result=Counter();failed=[]
    for name in ('dev','fresh','draw','off'):
        for (k,c,a),(t,q,b)in zip(read('110',name),read(v,name),strict=True):
            assert k==t and c==q
            result['cases']+=1
            if b.get('failed'):
                failed.append([name,k,b['failed']])
                continue
            assert a['played']==b['played']
            if a['played']:
                assert a['midi']==b['midi']
                result['rolls']+=1
            if not c['florid']:assert a['midi']==b['midi']
    if v=='113':assert len(failed)==1 and failed[0][1][:2]==('Thirds',9)
    else:assert not failed
    return dict(result,failed=failed)
def check():
    run.init('114')
    result={}
    for v,n in [('113',524),('114',529)]:
        rebuild(v)
        spec=get(v,'candidate')
        archive=spec['after_sha256']
        for name in ('regression','accepted','history'):assert get(v,name)['archive']==archive
        reg=get(v,'regression')
        assert reg['summary']['calls']==400
        errors=[(r['case'],r['bad'])for r in reg['jobs']if r['bad']]
        assert errors==([('extra-22',['direction'])]if v=='113'else[])
        assert get(v,'accepted')['native']==185 and get(v,'accepted')['bridge']==220
        assert get(v,'history')['unchanged']==16
        result[v]=dict(archive=archive,browser=browser(v,n),panels=panels(v),regression=errors)
    o=get('113','report')
    assert o==all_reports('113')
    fixed=all_reports('114')
    for group in ('selected','new','conditioned','levels'):assert fixed[group]==o[group]
    result['unchanged']=sum(len(load('114',g))for g in ('selected','new','conditioned','levels'))
    hands=[get('114','hands'+v)for v in ('111','114')]
    assert hands[0]['jobs']==hands[1]['jobs']
    chord=Counter()
    for name,r in hands[1]['organs'].items():
        a=hands[0]['organs'][name]
        assert all(z['third']for z in r['held'])
        assert len(r['held'])==3 and r['passaggi']>0
        assert [z['pcs']for z in a['held']]==[z['pcs']for z in r['held']]
        if name.endswith('-V'):
            assert len(r['marks'])==3 and all(mark[2]=='cantizans'and mark[3]==2 and mark[5]==mark[4]+1 for mark in r['marks'])
            chord['leading']+=3
        else:assert not r['marks']
        chord['thirds']+=3
        chord['divisions']+=r['passaggi']
    cut=hands[1]['cut']
    assert cut['worker']==adapter()[1]
    assert cut['malformed']==7 and len(cut['calls'])==3 and all(z['pause']<=80 for z in cut['calls'])
    result['hands']=chord
    save(D/'receipt.json',result)
    print(result['114'],result['unchanged'],chord)
if __name__=='__main__':check()

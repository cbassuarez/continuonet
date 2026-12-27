"""Rebuild the four stages from the pinned R089 ZIP and audit all saved comparisons."""
from pathlib import Path
from importlib import import_module
from tempfile import TemporaryDirectory
import json,math,sys,zipfile
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P),str(D),str(P/'round092'),str(P/'round089')]
from round025.build import hashes,seal
from count89 import inventory
from audit95 import sha,audit
import contacts92,fit92,span95,capture92,compare92
def get(f):return json.loads(f.read_bytes())
def same(a,b):assert json.loads(json.dumps(a,allow_nan=False))==b
def rebuild(v):
    m=import_module('round'+v+'.build')
    d=m.D
    spec=get(d/'candidate.json')
    p=L/d.name/spec['source']
    assert sha(p.with_suffix('.zip'))==spec['after_sha256']
    with TemporaryDirectory()as tmp:
        replica=seal(m.stage,Path(tmp),m.PIN,v)
        assert p.name==replica.name and hashes(p)==hashes(replica)
        assert sha(replica.with_suffix('.zip'))==spec['after_sha256']
        with zipfile.ZipFile(replica.with_suffix('.zip'))as f:
            assert f.testzip()is None
            assert get(replica/('r'+v)/'manifest.json')['sha256']==spec['checkpoint']
    return p
def tests(p):
    from importlib.util import module_from_spec,spec_from_file_location
    spec=spec_from_file_location('room',p/'r092/room92.py')
    m=module_from_spec(spec);spec.loader.exec_module(m)
    ref=m.reference()
    assert len(ref)==3 and math.isclose(ref[2],.360156,rel_tol=1.e-12)
    n=0
    for a in (.08,.12,.16,.20,.24,.28):
        for b in (.07,.11,.14,.17,.2):
            for h in (0,.021,.022,.023,.056,.079,.084,.115,.124,.168,.216):
                for spare in (-.02,.0,.009,.03,.084,.30):
                    changes=m.budget(a,b,h,spare,ref);n+=1
                    if not .022<h<a or a+b>=ref[2] or spare<.012 or a-h>=ref[0]/2:
                        assert changes is None
                    if changes:
                        assert changes[0]>=.012 and changes[1]>=0
                        assert sum(changes)<=spare+1.e-8 and sum(changes)+a+b<=ref[2]+1.e-8
    return n
def site(v,prior):
    d=P/('round'+v)
    k=L/d.name
    spec=get(d/'candidate.json')
    links=get(k/'links.json')
    routes=get(d/'routes.json');info=routes['info']
    before=get(P/('round'+prior)/'routes.json')['info']
    for field in ('entry','ui','bridge','transportBridge','wholeScoreLimit'):assert before[field]==info[field]
    assert info['entry']=='reader.chains' and info['model']==spec['after_sha256']
    assert links['checkpoint']==info['checkpoint']==spec['checkpoint']
    assert len(links['takes'])==routes['count']
    older=get(L/('round'+prior)/'links.json')
    assert older['takes'].items()<=links['takes'].items() and links['maxErrorMs']<2.501
    sound=get(d/'sound.json');assert sound['session']==info['session']
    for name,data in sound['files'].items():assert sha(k/(name+'.wav'))==data['sha256']
    for r in sound['windows']:
        if r['control']:assert r['whole']['rms']<1.e-5
        else:assert r['exposed']['rms']>1.e-4
    count=0
    for file,result in [('takes','fresh'),('before','fresh089')]:
        t=get(d/(file+'.json'));check=get(d/(result+'.json'))
        assert t['checkpoint']==check['checkpoint'] and not check['errors']
        assert len(check['observed'])==len(t['cases'])
        for key,c in t['cases'].items():
            r=check['observed'][c['label']]
            assert r['fixed']and r['identical']and r['maxSeconds']<1.e-8
            assert r['hit']['midi']==c['sha256'] and r['hit']['notes']==c['contacts']
            assert sha(k/('takes-player-'+t['checkpoint'][:12])/(key+'.mid'))==c['sha256']
            count+=1
    return dict(links=routes['count'],waves=len(sound['files']),freshChecks=count)
def check():
    s=P/'round092'
    same(contacts92.record(),get(s/'contacts.json'))
    parts=contacts92.read()
    same(fit92.freeze(parts),get(s/'choice.json'));same(fit92.final(parts),get(s/'checks.json'))
    same(span95.freeze(),get(D/'span.json'))
    rebuilt={}
    for v in ('092','093','094','095'):
        p=rebuild(v)
        rebuilt[v]=p.name
        same(compare92.audit(v),get(P/('round'+v)/'spacing92.json'))
    q=tests(p)
    for v in ('089','093','095'):
        d=P/('round'+v)
        c=inventory(d)
        if v=='095':c['additionalEmpiricalCaps']=1
        assert c==get(d/'parameters.json')
        if v=='089':continue
        z=audit(v);same(z,get(d/'audit95.json'))
        calls=get(d/'accepted.json');old=get(P/'round089/accepted.json')
        assert all(calls[k]==old[k]for k in ('native','contacts','ledgers','bridge','responses','invalid'))
        if v=='095':
            for name,report in z['panels'].items():
                n=report['counts']
                for flag in ('lost','over25','leftTiming','leftIdentity','leftFinger','rightIdentity','pitchOrder',
                             'end','fixed','site','stepLost','thirdLost','choice','written','unexplained','act'):
                    assert not n.get(flag),(name,flag,n.get(flag))
            assert z['panels']['dense']['counts']['recovered']==1
            assert z['panels']['cross']['counts']['identical']==576
    assert capture92.load('093','listening')==capture92.load('095','listening')
    return dict(rebuilt=rebuilt,limits=q,earlier=site('093','089'),current=site('095','093'))
if __name__=='__main__':
    result=check()
    print(result)
    (D/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')

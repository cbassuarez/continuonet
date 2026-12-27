"""Verify the sealed build, the inherited controls and both kinds of playback."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/version)for version in ('round104','round095')]
from verify95 import rebuild
from panel104 import sequence,SOURCE

def read(name,d=D):return json.loads((d/(name+'.json')).read_bytes())

def main():
    rebuild('117')
    old=D.parent/'round115'
    m=read('candidate')
    tests=read('regression');controls=read('accepted')
    assert controls['archive']==m['after_sha256']==tests['archive']
    assert tests['jobs']==read('regression',old)['jobs'] and not tests['summary']['bad']
    for k in ('native','contacts','ledgers','bridge','responses','invalid'):
        assert controls[k]==read('accepted',old)[k]
    takes=read('takes');live=read('fresh');project=read('project')
    routes=read('routes');site=routes['info'];sound=read('sound')
    assert site['session']==sound['session']==live['session']
    assert site['transportBridge']==project['bridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    assert not live['errors'] and project['withdrawn']==16
    assert routes['count']==read('routes',old)['count']+len(takes['cases'])
    for mode in ('rest','bare','heard'):
        matches=[x['pitches']for x in project['rows']if x['request']==mode]
        assert len(matches)==2 and all(len(x)>1 if mode=='heard' else x==([50]if mode=='bare'else[])for x in matches)
    assert all(x['checkpoint']==m['checkpoint'] for x in (site,sound,project,takes,live))
    count=Counter()
    for tag,n in [('panel',60),('extra',72)]:
        a,b=[read(tag+v)for v in ('115','117')]
        assert a['checkpoint']==read('candidate',old)['checkpoint']and b['checkpoint']==m['checkpoint']
        u,v=a['cases'],b['cases']
        assert len(u)==n and set(u)==set(v)
        sums=Counter()
        for label,x in u.items():
            y=v[label]
            assert x['floor']==y['floor']and x['cadences']==y['cadences']
            changed=x['midi']!=y['midi']
            assert changed==bool(y['renewals'])
            assert not x['renewals'] and all(r['held']>=1 for r in y['renewals'])
            if not x['quiet']or label.startswith(('quick','tie','figures')):assert not changed
            if label=='reported':
                assert y['gap']<8<x['gap'] and len(y['renewals'])>=2
            for k in ('ms','last30'):
                if x['quiet']:sums[k]+=x['quiet'][k][0]-y['quiet'][k][0]
            count.update(readings=1,changed=changed)
        assert sums['ms']>0 and sums['last30']>0
    before=read('before')
    for ident,t in takes['cases'].items():
        label=t['label']
        r=live['observed'][label]
        assert r['identical'] and r['hit']['midi']==t['sha256']
        assert r['hit']['notes']==t['contacts'] and r['maxSeconds']<1.e-8
        assert len(r.get('struck',[]))==len(t['witness'])
        assert (t['sha256']==before['cases'][ident]['sha256'])==(label=='quick')
        count.update(freshKeys=t['contacts'],samplerKeys=len(t['witness']))
    for name,r in sound['files'].items():
        assert sha256((L/(name+'.wav')).read_bytes()).hexdigest()==r['sha256']
    for w in sound['windows']:
        assert (w['delta']['rms']>.0002)==(w['label']!='quick')
        if w['label']=='pedal':
            assert w['priorToLift'][0]==0 and w['priorToLift'][1]>.01 and len(w['retakes'])==8
    print(m['source'],dict(count),routes['count'])

if __name__=='__main__':main()

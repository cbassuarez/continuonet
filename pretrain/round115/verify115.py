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
    rebuild('115')
    old=D.parent/'round114'
    m=read('candidate')
    tests=read('regression');controls=read('accepted')
    assert controls['archive']==m['after_sha256']==tests['archive']
    assert tests['jobs']==read('regression',old)['jobs'] and not tests['summary']['bad']
    for k in ('native','contacts','ledgers','bridge','responses','invalid'):
        assert controls[k]==read('accepted',old)[k]
    takes=read('takes');live=read('fresh');meter=read('meter');stream=read('stream')
    routes=read('routes');site=routes['info'];sound=read('sound')
    assert site['session']==sound['session']==stream['session']==live['session']
    assert site['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest() and site['upbeat']
    assert not live['errors']and not stream['errors']
    assert routes['count']==read('routes',old)['count']+len(takes['cases'])
    assert all(x['checkpoint']==m['checkpoint'] for x in (site,sound,stream,meter,takes,live))
    assert meter['notation']==dict(layouts=150,slots=2700)
    count=Counter()
    for name,row in meter['cases'].items():
        assert row['rejected']==10 and row['stages'][-1]['windowTrim']
        for i,s in enumerate(row['stages']):
            assert s['previous']==i and s['phase']>0 and bool(s['carried'])==bool(i)
            count.update(streamed=1,contacts=s['notes'])
    before=read('before')
    for ident,t in takes['cases'].items():
        label=t['label']
        r=live['observed'][label]
        assert r['identical'] and r['hit']['midi']==t['sha256']
        assert r['hit']['notes']==t['contacts'] and r['maxSeconds']<1.e-8
        assert len(r['struck'])==len(t['witness'])>0
        assert (t['sha256']==before['cases'][ident]['sha256'])==(label=='control')
        count.update(freshKeys=t['contacts'],samplerKeys=len(t['witness']))
    a,b=stream['got'][:2];z=stream['layout']
    assert a['phase']==b['phase']==2880 and b['uses']==2 and b['words']==7
    assert z['old']==z['modern']==1 and z['plain']==3 and not z['reset']
    assert stream['sent'][1]['prior']==a['digest']
    for name,r in sound['files'].items():
        assert sha256((L/(name+'.wav')).read_bytes()).hexdigest()==r['sha256']
    for w in sound['windows']:
        assert (w['change']['rms']>.0002)==(w['label']!='control') and not w['shifts'][0]
    print(m['source'],dict(count),routes['count'])

if __name__=='__main__':main()

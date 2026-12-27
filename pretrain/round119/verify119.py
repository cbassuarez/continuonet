"""Rebuild and reconcile each proposed touch with committed events and fresh playback."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round095')]
from compare119 import study,inspect
from controls119 import compare
from verify95 import rebuild
from panel104 import sequence,SOURCE

def read(name,d=D):return json.loads((d/(name+'.json')).read_bytes())
def ordinary(d,prior):
    m=read('candidate',d)
    rebuild(d.name[5:])
    tests=read('regression',d);controls=read('accepted',d)
    assert tests['archive']==controls['archive']==m['after_sha256']
    assert m['parent']==read('candidate',prior)['after_sha256']
    assert len(tests['jobs'])==tests['summary']['calls']==400 and not tests['summary']['bad']
    for k in ('native','bridge','invalid'):assert controls[k]==read('accepted',prior)[k]
    return m
def live(d,old,l):
    m=read('candidate',d)
    routes=read('routes',d);site=routes['info']
    takes=read('takes',d);before=read('before',d)
    fresh=read('fresh',d);sound=read('sound',d)
    assert not fresh['errors']and before['checkpoint']==read('candidate',old)['checkpoint']
    assert all(x['checkpoint']==m['checkpoint']for x in (site,takes,fresh,sound))
    assert site['session']==fresh['session']==sound['session']
    assert site['entry']=='reader.chains'and site['model']==m['after_sha256']
    assert site['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    assert routes['count']==read('routes',old)['count']+len(takes['cases'])
    count=Counter(routes=routes['count'])
    for name,f in sound['files'].items():
        assert sha256((l/(name+'.wav')).read_bytes()).hexdigest()==f['sha256']
    for ident,t in takes['cases'].items():
        label=t['label'];r=fresh['observed'][label]
        assert r['identical'] and r['hit']['midi']==t['sha256']
        assert r['hit']['notes']==t['contacts'] and r['maxSeconds']<1.e-8
        assert len(r.get('struck',[]))==len(t['witness'])
        assert (t['sha256']==before['cases'][ident]['sha256'])==(label=='control')
        count.update(cases=1,freshKeys=t['contacts'],samplerKeys=len(t['witness']))
    return count
def main():
    old=D.parent/'round117'
    ordinary(D,old)
    for k in ('contacts','ledgers','responses'):assert read('accepted')[k]==read('accepted',old)[k]
    assert read('regression')['jobs']==read('regression',old)['jobs']
    assert read('responses')==study('119') and read('controls')==compare('119')
    for tag,v in [('styles','119'),('base','117')]:assert read(tag)==inspect(v)
    counts=read('responses')['counts']
    assert not counts['air']['midi'] and sum(g.get('fail',0)for g in counts.values())==0
    assert sum(g.get('versusUniform',0)for g in counts.values())>0
    assert counts['chaconne']['group']>counts['chaconne']['solo']
    assert counts['passacaille']['solo']>counts['passacaille'].get('group',0)
    for name,key in [('3/4','chaconne / passacaille'),('3/2','chaconne / passacaille'),
                     ('6/8','air / sicilienne'),('12/8','air / sicilienne')]:
        pair=name+' '+key
        assert read('styles')['pairs'][pair]['midi']>read('base')['pairs'][pair]['midi']==0
    count=live(D,old,L)
    for w in read('sound')['windows']:assert (w['change']['rms']>.001)==(w['label']!='control')
    print('R119',dict(count))
if __name__=='__main__':main()

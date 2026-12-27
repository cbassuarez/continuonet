"""Explicit turns, exact projection, omissions, damage, and continuation checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel104 import *

def refused(fn):
    try:fn()
    except ValueError as exc:return str(exc)[:100]
    raise AssertionError('accepted damage')

def experiment():
    spec=run.init('104')
    import reader
    from r104 import bass104
    from r029 import join29
    from r031 import commit31
    realize,_=adapter()
    manual=dict(bpm=86,instrument='harpsichord',key='Am',meter='4/4',passes=3,pince=dict(event=6),
        school='continuo',seed=28006,text='A2*2 C3:6 D3 | F3:763*2 E3:853*2',timing='micro')
    p=reader.chains(**manual)
    assert 'bass104'not in p['round024']
    pin=p['round024']['pince']
    assert pin['status']=='explicit'
    commit31.check(pin,p['fingering']['assignments'])
    old=reader.verified24(p)
    crowded=dict(manual,school='couperin',seed=28001,text='A2*2 C3:6 D3 | F3:763*2 E3:85#3*2',pince=dict(event=11))
    decline=reader.chains(**crowded)
    refused_site=decline['round024']['pince']
    assert refused_site['status']=='declined'
    assert sha256(reader.verified24(decline)).hexdigest()==refused_site['reference']
    configs=[c for tag,c,r in read('104')if tag[2]=='open'and r['turns']and tag[0]in ('Folia','Passamezzo antico')]
    assert configs
    out=dict(checkpoint=spec['checkpoint'],manual=sha256(old).hexdigest(),crowded=refused_site['decisions'][0]['reason'],tests=[])
    for c in [configs[0],configs[-1]]:
        fixed=dict(c)
        p=reader.chains(**fixed)
        verify(p,c)
        mark,=p['round024']['bass104']
        j=mark['event']
        def omit_added(q):
            notes=reading(q)['notes']
            return [n for n,a in zip(notes,q['actions'],strict=True) if a['bass'] or a['hand']=='R']
        masked=reader.chains(**fixed,projection=omit_added)
        assert 'bass104'not in masked['round024']
        with patch.object(bass104,'intensity',return_value=0):
            control=reader.chains(**fixed,projection=omit_added)
        assert reader.verified24(masked)==reader.verified24(control)
        assert control['round024']['join29']['after']==masked['round024']['join29']['after']
        projection=lambda q:reading(q)['notes']
        trial=reader.chains(**fixed,projection=projection)
        assert reader.verified24(trial)==reader.verified24(p)
        # The bridge enumerates emitted actions, the native solver enumerates fingers.
        # Preserve both digests and require all fields, independent of simultaneous order.
        def normalized(q):
            body=deepcopy(join29.state_of(q['round024']['join29']['after']))
            body['physical']['rows'].sort(key=lambda r:json.dumps(r,sort_keys=True))
            return body
        assert normalized(trial)==normalized(p)
        damage=deepcopy(p)
        damage['round024']['bass104'][0]['notes'][1][0]+=1
        reason=refused(lambda:reader.verified24(damage))
        wire=p['round024']['join29']['after']
        broken=deepcopy(wire)
        broken['body']['stages']+=1
        refused(lambda:join29.state_of(broken))
        nex=continued(dict(fixed,seed=fixed['seed']+1),json.loads(json.dumps(wire)))
        follow=reader.chains(**nex)
        verify(follow,nex)
        assert follow['round024']['join29']['before']==wire['digest']
        assert all(row['event']+fixed['continuation']['keep']-j>=8 for row in follow['round024'].get('bass104',[]))
        masks={}
        for label,kw in [('bare',dict(hands=[[j,0,1,'solo']])),('rest',dict(silent=[j])),
                ('light',dict(light=[next(i for i,s in enumerate(p['structure']) if s['event']==j)]))]:
            seen=[]
            root=reader.chains
            def watch(*a,**options):
                part=root(*a,**options);seen.append(part);return part
            with patch.object(reader,'chains',watch):reply=json.loads(realize(json.dumps(dict(c,**kw))))
            assert 'error'not in reply,(label,reply.get('error'))
            q,=seen
            log=q['round024'].get('bass104',[])
            assert label=='bare'or not any(d['event']==j for d in log)
            a,b=reply['bass'][j:j+2]
            if label=='rest':assert not any(x<b-1.e-6 and y>a+1.e-6 for _,x,y,_ in reply['notes'])
            if label=='bare':assert not any(x<b-1.e-6 and y>a+1.e-6 and m>mark['pitch']+2 for m,x,y,_ in reply['notes'])
            verify(q,c)
            masks[label]=[d['event']for d in log]
        out['tests'].append(dict(seed=c['seed'],event=j,neutral=control['round024']['sha256'],
            projected=p['round024']['sha256'],subsequent=follow['round024']['sha256'],damage=reason,masks=masks))
    save(D/'guard.json',out)
    print([r['masks']for r in out['tests']])
if __name__=='__main__':experiment()

"""Exercise the real continuation contract, its comparison arms and the listening cuts."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import gzip,json,sys,wave
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round121'),str(P/'round119'),str(P/'round104')]
import returns167 as study
from verify119 import ordinary
from compare121 import streams

def doc(name,root=D):return json.loads((root/(name+'.json')).read_bytes())

def inherited():
    old=P/'round165'
    spec=ordinary(D,old)
    assert doc('regression')['jobs']==doc('regression',old)['jobs']
    for key in ('contacts','responses','ledgers'):
        assert doc('accepted')[key]==doc('accepted',old)[key]
    current=streams('167')
    assert current['checkpoint']==spec['checkpoint']
    assert dict(current,checkpoint=doc('candidate',old)['checkpoint'])==doc('returns',old)
    for name in ('with','without','replay'):
        def rows(folder):
            data=json.loads(gzip.decompress((folder/('returns-'+name+'.json.gz')).read_bytes()))
            assert data['checkpoint']==doc('candidate',P/folder.name)['checkpoint']
            return data['data']
        assert rows(L)==rows(L.parent/old.name)
    return current['total']

def trials():
    old,new=map(study.read,('165','167'))
    assert set(old)==set(new)=={row[0]for row in study.programs()}
    out=Counter()
    for tag,config,*_ in study.programs():
        x,y=old[tag],new[tag]
        assert x['stages']==y['stages']==2
        assert all(x[k]==y[k]for k in ('before','earlier','preceding','request'))
        a,b,h=x['current'],y['current'],y['without']
        assert b['role']==1 and b['seed']==config['seed']
        assert all(a[k]==b[k]==h[k]for k in ('score','seed','role','pause','bass'))
        lower=lambda z:[n for n in z['notes']if n[-1]!=2]
        for u,v in zip(lower(a),lower(b),strict=True):
            assert u[2:]==v[2:] and max(abs(u[j]-v[j])for j in (0,1))<=2
        for v in (a,h):
            assert (b['midi']!=v['midi'])==(b['notes']!=v['notes'])==(b['physical']!=v['physical'])
        assert all(result is None for _,_,result in h['queries'])
        seen=any(result for _,_,result in b['queries'])
        if not seen:assert b['midi']==h['midi']==a['midi']
        out.update(returns=1,used=int(seen),queries=len(b['queries']),issued=len(b['notes']),
                   against165=int(a['midi']!=b['midi']),againstEmpty=int(h['midi']!=b['midi']),
                   alteredClock=int(a['clock']!=b['clock']),lowerTime=int(a['lower']!=b['lower']))
    assert (out['returns'],out['used'],out['against165'],out['againstEmpty'])==(60,56,33,32)
    return dict(out)

def packet_checks():
    study.run.init('167')
    from r167 import named167
    from r029 import join29
    from r024.ledger24 import fingerprint
    c,_=study.assemble(next(study.programs()))
    original=c['continuation']['after']
    body=join29.state_of(original)
    def check(b):return join29.state_of(dict(body=b,digest=fingerprint(b)))
    def clone():return json.loads(json.dumps(body))
    def record(b):return b['strains']['recall']['A']
    def rows(b):return record(b)['keys']
    size=record(body)['ticks']
    query=named167.contacts
    assert query(body,size,0,size)==[tuple(q)for q in rows(body)]
    assert not query(body,size+1,0,size)and not query(body,size,size,1)
    assert query(body,size,0,87)==[(0,74)] and query(body,size,87,62)==[(0,65)]
    # Legacy named packet. Neither an unnamed preceding hand nor B should supply A's keys.
    b=clone();s=b['strains'];del s['recall'],s['focus']
    assert not query(check(b),size,0,size)
    assert study.one(dict(c,continuation=dict(after=dict(body=b,digest=fingerprint(b)),keep=None)))[1]['midi']==study.read('167')['perch-0-0']['without']['midi']
    del b['strains']
    assert query(check(b),size,0,size) and query(b,size,0,size)!=query(body,size,0,size)
    # New episode and terminal alias of an existing episode.
    b=clone();b['strains']['focus']='C';del b['form106']
    assert not query(check(b),size,0,size)
    b=clone();b['form106']['score']='f'*64
    assert query(check(b),size,0,size)==query(body,size,0,size)
    for test,mean in (([],0),([[0,72],[1,72],[size-1,72]],72)):
        b=clone();record(b)['keys']=test
        for log in (b['form106'],b['strains']['heard']['A']):log['past'][-1][3]=mean
        assert query(check(b),size,0,size)==list(map(tuple,test))
    # Recompute the envelope for content errors so each reaches semantic validation.
    bad=[
        lambda b:b.update(closed=True),
        lambda b:b.update(strains=[]),
        lambda b:b['strains'].pop('focus'),
        lambda b:b['strains'].pop('recall'),
        lambda b:b['strains'].update(focus=''),
        lambda b:b['strains'].update(focus='C'),
        lambda b:b['strains'].update(focus='B'),
        lambda b:b['strains']['recall'].pop('B'),
        lambda b:b['strains']['heard'].pop('B'),
        lambda b:b.pop('form106'),
        lambda b:record(b).update(ticks=True),
        lambda b:record(b).update(ticks=0),
        lambda b:record(b).update(other=False),
        lambda b:record(b).update(keys=[]),
        lambda b:record(b).update(keys=None),
        lambda b:rows(b).insert(0,rows(b)[0]),
        lambda b:rows(b).reverse(),
        lambda b:rows(b).append([size,70]),
        lambda b:rows(b)[0].__setitem__(0,-1),
        lambda b:rows(b)[0].__setitem__(1,True),
        lambda b:rows(b)[0].__setitem__(1,128),
        lambda b:rows(b)[0].__setitem__(1,74.0),
        lambda b:rows(b)[0].append(1),
        lambda b:b['strains']['heard']['B']['past'][-1].__setitem__(3,50)]
    for i,change in enumerate(bad):
        b=clone();change(b)
        try:check(b)
        except ValueError:continue
        raise AssertionError(i)
    b=clone();rows(b)[0][1]+=1
    try:join29.state_of(dict(body=b,digest=original['digest']))
    except ValueError as e:assert 'Damaged' in str(e)
    else:raise AssertionError('unchanged digest')
    assert fingerprint(body)==original['digest']
    return len(bad)+1

def excerpts():
    audio=doc('sound');m=doc('memory');strict=doc('at-attack')
    assert audio['checkpoint']==m['checkpoint']==strict['checkpoint']==doc('candidate')['checkpoint']
    assert not strict['examples'] and len(m['examples'])==13
    assert len(audio['windows'])==len(audio['files'])==2 and audio['sr']==44100
    for w in audio['windows']:
        k=str(w['steps']);name='memory-'+k
        assert w['label']==m['selected'][k]
        assert w['before']['rms']<1.e-5 and w['gesture']['rms']>.001
        assert 0<w['hiddenFirst']<w['restoredAt']<w['restoredKey']
        assert abs(w['restoredKey']-w['restoredAt']-w['hiddenFirst'])<.00051
        a=audio['files'][name]
        fn=L/(name+'.wav')
        assert sha256(fn.read_bytes()).hexdigest()==a['sha256']
        with wave.open(str(fn))as f:
            assert f.getframerate()==44100 and f.getnchannels()==2 and f.getsampwidth()==2
            assert round(f.getnframes()/44100,3)==a['duration']
            assert abs(a['duration']-(w['restoredAt']*2-.88))<.0011

if __name__=='__main__':
    print('ordinary',inherited())
    print('named',trials())
    excerpts()
    print('damaged or inconsistent returns rejected',packet_checks())

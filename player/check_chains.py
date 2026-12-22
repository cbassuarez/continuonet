"""Standing tests for the R008 study. Use Python without -O."""
from types import SimpleNamespace
import hashlib,json
import numpy as np
import reader, texture, chains23 as ch, support23, assess10,keyaudit,substitution15

def small():
    bare=texture.Written(48,'53',(0,4,7),(),1,False)
    full=texture.Written(48,'53',(0,4,7),(4,7),1,False)
    inv=texture.Written(48,'6',(0,4,9),(4,9),1,True)
    seven=texture.Written(48,'7',(0,4,7,10),(10,4),1,True)
    assert ch.identify(bare,[60,64,67])==0
    assert ch.identify(bare,[64,67])==ch.identify(full,[64,67])==1
    assert ch.identify(bare,[60,64])==ch.identify(seven,[64,70])==2
    for s,keys in [(full,[60,64]),(bare,[60,67]),(inv,[60,64]),(bare,[64,65]),(seven,[67,70]),(bare,[64,64,64])]:
        assert ch.identify(s,keys)==-1
    dyad=[(60,-.2,2.),(64,.04,1.)]
    start=ch.hear(bare,1.,dyad)
    assert start.label==2 and start.held==(60,)
    assert ch.hear(bare,1.,dyad+[(67,1.,2.)])==start
    assert ch.hear(bare,1.,dyad+[(65,0,1.)]).label==-1
    assert ch.hear(bare,1.,dyad+[(65,.1,1.)]).label==-1
    assert ch.hear(full,1.,dyad).label==-1
    assert ch.hear(bare,1.,dyad+[(67,.01,1.)]).label==0
    assert ch.occupancy((60,64),1.,dyad+[(65,0,1.)])==(0.,0.)
    assert ch.distribution(full,inv,[start],'selected')[2]==0
    assert np.allclose(ch.distribution(bare,inv,[start],'selected',[0,2])[1],0)
    assert ch.distribution(bare,inv,[start],'selected',[0])[0]==1.
    try:ch.distribution(full,inv,[start],'selected',[0,2])
    except ValueError:pass
    else:raise AssertionError('written fifth omitted')
    for delta in range(-8,7):
        b=SimpleNamespace(degrees={4:(4+delta)%12,5:(6+delta)%12})
        for k in (66+delta,78+delta):
            m=76+delta
            assert support23.dyad(tuple(sorted((m,m,k))),b)==(m,k)
            assert support23.dyad(tuple(sorted((m,k,k))),b)is None
            assert support23.dyad(tuple(sorted((m,m,k+1))),b)is None
    return dict(classes=3,explicit=True,with_interference=True,dyads=30)

config=[
    dict(key='Am',meter=3,instrument='harpsichord',title='Five bars in A minor',
       text='A2*3 | C3*1.5 B2:6*1.5 | F3*3 | D3*1.5 F3:6*1.5 | E3:54-5#3*3',
       passes=6,finish='A2:53*3',bpm=95,seed=71102),
    dict(key='Em',meter=3,instrument='organ',title='Organ ground in E minor',
       text='E3:53*3 | D3:6*3 | C3:53*3 | B2:54-5#3*3',
       passes=5,finish='E3:53*3',bpm=78,seed=71141)]
hashes=['af0beadf27bb3bf7eb8b89adaca26abc26724001dd2d5911e3820e57b288e8d0',
        '5e2a946c4a6b5ea70a45b962cb7fc875d5b7f347aebb4409ee975f4651166dbe']
def play(j):
    p=reader.chains(**config[j],rh_options={'school':'couperin'})
    mid=assess10.encode(p)
    h=hashlib.sha256(mid).hexdigest()
    assert h==hashes[j],h
    ns,tm,q=keyaudit.decode(mid)
    assert q==960 and keyaudit.scan(ns,tm,q)['passed']
    assert substitution15.verify(ns,tm,q,p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert p['temperament']['reference_hz']==415
    assert p['temperament']['temperament']=='quarter-comma meantone'
    r=[v['support23'] for v in p['voicelines']]
    if not j:
        assert [x['plan'] for x in r[1:5]]==[0,1,2,0]
        assert [x['heard']['label']for x in r[1:5]]==[0,1,2,0]
        assert r[4]['prior']==[0,0,1,2]
        l,k=[round(q*s['t'])for s in p['structure'][3:5]]
        assert not any(a<k and b>l and m%12==0 and t==2 for a,b,m,t in ns)
        assert [m for a,b,m,t in ns if a<k<b and t==2]==[77]
        assert set(r[4]['heard']['held'])=={77}
    else:
        proofs=p['counterpoint']['retained'][:2]
        assert [z['fifth']for z in proofs]==[78,66]
        for z in proofs:
            a,b=z['cut'],z['release']
            assert [m for l,u,m,t in ns if l<a<u and t==2]==[76]
            assert [m for l,u,m,t in ns if l<b<u and t==2]==[z['fifth']]
            assert any(l==b and m==75 and t==2 for l,u,m,t in ns)
            assert not r[z['slot']+1]['prior']
    return dict(notes=len(ns),midi=h,frames=len(r))
if __name__=='__main__':
    assert __debug__
    print(json.dumps(dict(controls=small(),chain=play(0),prepared=play(1)),indent=1))

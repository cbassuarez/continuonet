"""Stand-alone MIDI, observation and placement checks for R009."""
from collections import Counter
import hashlib,json
from dataclasses import asdict
import numpy as np
import assess10,keyaudit,substitution15,reader
import open24 as op,return24 as pol,parts24
def unit():
    pair=op.frame(48,[(64,-.1,1.2),(67,.04,.85),(60,.11,.14)])
    assert pair.keys==(64,67)
    assert pair==op.frame(48,[(64,-.1,1),(67,.04,.85),(60,.11,.14),(72,1.,1.4)])
    assert op.frame(48,[(64,.2,.31),(67,.38,.48)]).keys==()
    assert op.arrival(72,[(60,.0,.9)])[0]==0
    assert op.arrival(72,[(72,-.01,.9)])[0]==-1
    assert op.arrival(72,[(72,.01,.09),(72,.4,.9)])[0]==-1
    assert op.arrival(72,[(72,.2,.9)])[0]==1
    assert op.arrival(72,[(72,.25,.9)])[0]==2
    orig=(pair,);alter=[asdict(op.frame(48,[(60,0.,1.),(64,.1,.9)]))]
    try:parts24.view(orig,'selected',dict(at=1,observations=alter),1)
    except ValueError:pass
    else:raise AssertionError('an intervention rewrote the previous position')
    assert pol.weights()['selected']==dict(part='recent',delay='history',fullness='recent',vacancy='recent')
    return True
def song(config,mode,signature,expected):
    opts=dict(school='couperin')
    if mode:opts['return24']=mode
    entry=reader.reentry if mode else reader.chains
    p=entry(**config,rh_options=opts)
    data=assess10.encode(p);notes,t,q=keyaudit.decode(data)
    assert hashlib.sha256(data).hexdigest()==signature
    assert p['temperament']['reference_hz']==415 and p['temperament']['temperament']=='quarter-comma meantone'
    assert keyaudit.scan(notes,t,q)['passed']and substitution15.verify(notes,t,q,p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared']and not p['counterpoint']['parallels']
    observed=[];hist=();count=Counter(u['event'] for u in p['structure'])
    for i,(slot,row)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        if not mode:
            assert 'choice24'not in row
            continue
        a=round(q*slot['t']);b=round(q*(slot['t']+slot['d']))
        contacts=[(m,(x-a)/(b-a),(min(y,b)-a)/(b-a))for x,y,m,h in notes if x<b and y>a and h==2]
        now=op.frame(slot['b'],contacts)
        assert pol.restore([row['observed24']])[0]==now
        if r:=row.get('choice24'):
            assert len(hist[-1].keys)==2 and r['target']in op.targets(hist[-1],slot['b'],slot['pcs'])
            w,roles,post,presence=parts24.distribution(hist,r['page'],r['target'],r['options'],mode)
            assert np.allclose(w,r['weights'],rtol=0,atol=1.e-10)and abs(sum(w)-1)<1.e-9
            assert list(roles)==list(r['roles'])
            assert parts24.choose(w,r['draw'])==r['suggested']
            assert r['taken']==r['suggested' if mode=='selected'else'old']
            assert op.arrival(r['target'],now.notes)[0]==r['accepted']['phase']
            if mode=='selected':
                assert r['accepted']['matched']
                observed.append((i,r['target'],r['accepted']['phase']))
        hist=(*hist,now)[-op.DEPTH:] if count[slot['event']]==1 else ()
    if mode=='selected':assert observed==expected
    return len(notes)
def main():
    assert __debug__ and unit()
    examples=[
        (dict(title='Six figures in C',text='C3 E3:6 F3 | D3 G2 C3',key='C',bpm=70,seed=91293,meter=3,instrument='harpsichord'),
         '3bdcc169362d6af6731010edd5e7313e3b3b0ddec0a858f87054f4e46949246d',
         '05e427e546cb080ae708af73a5c2ff36d59479f3d7b907cb0aade93563108e64',[(2,65,1)]),
        (dict(title='A chain of sixths in C',text='6 6 6 6 6 6 7*1.5 53*0.5',bass='E3 F3 G3 A3 B3 C4 G2 C3',
              key='C',meter=4,seed=91266,bpm=74,instrument='harpsichord'),
         'c62b5f8e8e47e0dda82cc0039db838f2e439f89702322f57d43a39602a7837bf',
         'b0d4609cc71a460534e42a53e4853ca63ec13fc64c9a95fc5a5e355ceb17667b',[(1,69,1),(2,76,0)])]
    rows={}
    for cfg,old,new,events in examples:
        a=song(cfg,None,old,[])
        assert song(cfg,'trace',old,[])==a
        rows[cfg['title']]=dict(reference=a,study=song(cfg,'selected',new,events),confirmed=events)
    print(json.dumps(rows,indent=1))
if __name__=='__main__':main()

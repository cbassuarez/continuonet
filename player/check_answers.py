"""End-to-end regression tests. Run from the unpacked player with checks enabled."""
from pathlib import Path
import hashlib
import json
import numpy as np
import answer27
import assess10
import keyaudit
import reader
import substitution15

GROUND=dict(text="F2*3 | A2:6*1.5 Bb2*1.5 | C3:54-53*3",key="F",passes=8,
            finish="F2:53*3",meter=3,bpm=92,seed=121224,title="A three-bar ciaccona in F")
SIXTHS=dict(text="6 6 6 6 6 6 7*1.5 53*0.5",bass="E3 F3 G3 A3 B3 C4 G2 C3",
            meter=4,key="C",seed=121141,bpm=67,title="A chain of sixths in C")
EXAMPLE="739096c62540bf1c557dbb11c39b918efa6e4903c5e3805694db45a5ba8aa443"
SHORT="65b1bd239dadf91828dfde7d53a6de989caae56ebc4151fa7244718a725bbfe7"
def checked(p):
    assert p['temperament']['reference_hz']==415
    assert p['temperament']['temperament']=='quarter-comma meantone'
    assert not reader.approaches(p)
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    blob=assess10.encode(p)
    notes,tempo,q=keyaudit.decode(blob)
    assert q==960 and keyaudit.scan(notes,tempo,q)['passed']
    assert substitution15.verify(notes,tempo,q,p['fingering']['assignments'])
    return hashlib.sha256(blob).hexdigest(),notes,tempo
def run():
    opts=dict(school='couperin')
    short=reader.answers(**SIXTHS,rh_options=opts)
    ref=reader.chains(**SIXTHS,rh_options=dict(opts,mobile24=True,guard_approaches=True))
    sha,_,_=checked(short)
    assert sha==SHORT and assess10.encode(short)==assess10.encode(ref)
    assert not any('answer27' in v for v in short['voicelines'])
    p=reader.answers(**GROUND,rh_options=opts)
    full,a,ta=checked(p)
    assert full==EXAMPLE,full
    muted=reader.answers(**GROUND,rh_options=dict(opts,mask27=[6]))
    alt,b,tb=checked(muted)
    cut=12*960
    prefix=lambda ns,t:(sorted((x,min(y,cut),m,h)for x,y,m,h in ns if x<cut),
                         [(x,v)for x,v in t if x<cut])
    assert prefix(a,ta)==prefix(b,tb)
    offered,masked=[r['voicelines'][6]['answer27']['offers'][0]for r in (p,muted)]
    x=offered['x']
    assert x['support']==60 and x['held']==[False,True]
    assert x['guide']==[[0.,65],[1.,69],[1.24375,72]]
    assert masked['x']==dict(x,past=[]) and x['past']
    for row in (offered,masked):
        probabil=answer27.predict(row['x'],answer27.parameters()['selected'])
        assert np.allclose(probabil,row['p'],atol=1.e-9,rtol=0)
    assert offered['p'][2]>masked['p'][2]
    assert any(m==62 and k==11801 and h==2 for k,u,m,h in a)
    assert not any(m==62 and k==11801 and h==2 for k,u,m,h in b)
    delta=min((x,m)for x,m in ({(x,m) for x,u,m,h in a if h==2}^{(x,m)for x,u,m,h in b if h==2}))
    assert delta==(11801,62)
    return dict(sixths=sha,full=full,masked=alt,first_new_attack=delta,notes=[len(a),len(b)])
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    print(json.dumps(run(),indent=2))

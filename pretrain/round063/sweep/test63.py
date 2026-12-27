"""Small branch tests in addition to the full end-to-end listening panels."""
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import patch
from itertools import permutations
import numpy as np
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel import earlier
earlier.init('063')
from r029 import join29
from r063 import landing63 as lp,motor63 as motor
import grips04

def check():
    base=dict(structure=[dict(t=i,event=i)for i in range(10)],
              voicelines=[dict(prior=(0,60+i))for i in range(10)])
    flow=dict(mode='wave',event=1,count=2)
    with patch.object(join29,'sevenths',return_value={5:'V'}),lp.plan(base,flow,dict(keep=9)):
        assert lp._active.get()=={4:(3840,64),7:(6720,67),8:(7680,68)}
        with lp.plan(base,dict(flow,mode='elide'),None):
            assert lp._active.get()is None
        choices=[[(52,64,67),(55,60,63)]]*10
        w=np.ones((2,2))
        assert not lp.constrain(7,w,choices,choices[7][0],choices[8][0])
        assert not np.any(w)
        w=np.ones((2,2))
        assert lp.constrain(3,w,choices,choices[3][1],choices[4][0])
        assert w.tolist()==[[1,0],[1,0]]
        p=Obj(env=Obj(path=[(60,64,67)]*10),a=3840,kb=Obj(ticks=lambda d:round(1000*d)),log=[{}])
        def note(lag=3,kind='place',hand='R'):
            return [(3840+lag,4190,64,hand,kind,True)]
        with patch.object(grips04,'feasible',return_value=True)as legal:
            for skip in [note(0),note(106),note(-5),note(kind='spread'),note(hand='L')]:
                assert lp.place(p,4,skip)is skip
            assert not legal.called
            original=note()
            assert lp.place(p,4,original)==note(0) and original==note() and legal.call_count==1
            legal.return_value=False
            assert lp.place(p,4,original)is original
    assert lp._active.get()is None
    for mode in range(4):
        t,y=motor.knots(916,4,mode,0)
        for i in range(1,len(t)):
            d=motor.drift(916,4,mode,t[i])
            assert abs(d-y[i])<1e-10
            assert abs(d-motor.drift(916,4,mode,t[i]-1.e-7))<1.e-9
            assert abs(d-motor.drift(916,4,mode,t[i]+1.e-7))<1.e-9

def null():
    sys.path.insert(0,str(D.parent/'pace'))
    from measure63 import moments
    from fit63 import unpack
    z=np.array([[.088,.091],[.072,.069],[.115,.119],[.086,.086],[.093,.100],[.111,.112]])
    sample,expected=moments(z,4)
    direct=[]
    for rows in permutations(z):
        y=moments(np.array(rows),4)[0]
        direct.append(y.T@y/len(y))
    np.testing.assert_allclose(expected,np.mean(direct,axis=0),atol=1.e-14,rtol=1.e-14)
    gram=sample.T@sample/len(sample)
    a=unpack(gram[np.triu_indices(len(gram))],4)
    for j in range(4):
        h,c=divmod(j,2)
        y=np.log(z/.1)
        series=np.array([[1,*y[i-4:i,h][::-1],y[i,c]]for i in [4,5]])
        np.testing.assert_allclose(a[j],series.T@series/len(series))
if __name__=='__main__':
    check()
    null()
    print('reserved entries, spread preservation, arc continuity and 720 paired permutations passed')

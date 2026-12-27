"""Does transient memory beat another take by the same performer? Include integer storage controls."""
import sys
from pathlib import Path
import json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from learn import read,prior,evaluate,law,write,MODES


def quantize(model,cap):
    packed=dict(model)
    size=0
    for key in MODES:
        a=np.asarray(model[key])
        scales=np.max(np.abs(a),axis=1,keepdims=True)/cap
        q=np.rint(a/scales).astype(np.int8)
        if cap==7:
            flat=q.ravel()
            payload=(flat[::2]&15)|((flat[1::2]&15)<<4)
            signed=np.column_stack((payload&15,(payload>>4)&15)).reshape(a.shape)
            rolled=np.where(signed>7,signed-16,signed)
            assert np.array_equal(rolled,q)
            size+=payload.nbytes
        else:
            size+=q.nbytes
            rolled=q
        packed[key]=(rolled*scales).tolist()
        size+=scales.nbytes
    return packed,size


def run():
    data,_=read()
    m=law.fitted()
    q8,b8=quantize(m,127)
    q4,b4=quantize(m,7)
    test=[r for r in data if r['work']>3]
    table=prior(test,m)
    stored={tag:prior(test,z) for tag,z in [('q8',q8),('q4',q4)]}
    samples={4:[],5:[]}
    draws=np.random.default_rng(25051).random(len(test))
    changes={name:dict(selected=0,modal=0,max_delta=0.) for name in ['q8','q4']}
    for draw,r in zip(draws,test):
        i=r['position']
        w,person,t=r['tag']
        assert (w,person,1+t%5) in table
        past=[u for u in table[r['tag']] if u[0]<i]
        other=[u for u in table[w,person,1+t%5] if u[0]<i]
        def prob(history,model=m):
            return law.predict(r['x'],i,history,'long',model)
        actual=prob(past)
        recent=[u for u in past if u[0]>=i-4]
        proxy=[u for u in other if u[0]<i-4]+recent
        p=dict(self=actual['classes'],same_player=prob(other)['classes'],
               other_old=prob(proxy)['classes'],recent=law.predict(r['x'],i,past,'recent',m)['classes'])
        for name,model in [('q8',q8),('q4',q4)]:
            approx=prob([u for u in stored[name][r['tag']] if u[0]<i],model)
            p[name]=approx['classes']
            tally=changes[name]
            tally['selected']+=int((draw<actual['up'])!=(draw<approx['up']))
            tally['modal']+=int(np.argmax(p[name])!=np.argmax(p['self']))
            tally['max_delta']=max(tally['max_delta'],abs(actual['up']-approx['up']))
        samples[w].append((r,p))
    write('control.json',dict(bytes=dict(full=sum(np.asarray(m[k]).nbytes for k in MODES),
        q8=b8,q4=b4),changes=changes,panels={w:evaluate(z) for w,z in samples.items()}))


if __name__=='__main__':
    run()

"""Derive a causal prefix from completed ACoRD intervals. No source event export."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from math import isclose
from bisect import bisect_left
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
sys.path[:0]=[str(D),str(PRE/'round059/contacts'),str(PRE/'round048/roll'),str(PRE/'round025/opening')]
from observations import read,digest
PINS={'pretrain/round060/entry/PLAN.md':'0e3e2639fb467248c750036d87c19def8c38142013fdd5ceb4cc57c2db85f056',
      'pretrain/round025/opening/learn.py':'bcda1e920bd92680810324d38d11aa326eb5335212e4077e6c8e6672c7b5ed50',
      'pretrain/round025/opening/touch25.py':'376613e5bd7f96eb12147468379c44e2b4d593dbdc232233417a47cd230202e7',
      'pretrain/round025/opening/touch25.json':'8dcf0aa062691186d9368a2be1942e0f5b4ca3d405d4b43870bf778f58f03b0e',
      'pretrain/round048/roll/inventory.py':'fcbd1a9ce8956cb1750a73c76295a1b0ac6e0e58841f7150e905ca25e729077e',
      'pretrain/round059/contacts/observations.py':'6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3'}
for k,h in PINS.items():assert digest(ROOT/k)==h,k
sys.path.insert(0,str(PRE/'round025/opening'))
import entry60,inventory,learn,touch25
assert Path(learn.__file__).resolve()==PRE/'round025/opening/learn.py'
TONICS={1:5,2:11,3:7,4:2,5:11}

def examples():
    parts=read()
    raw=inventory.events()
    position={(r['tag'],r['position']):r for r in raw}
    assert len(position)==5706
    histories=defaultdict(dict)
    rows=[]
    for tag,score,cells,notes in parts:
        w,m,k=tag
        times=[r[1]for r in notes]
        hist=[]
        old=[]
        periods=[]
        for i,r in sorted(cells.items()):
            if i-1 not in cells:hist,old,periods=[],[],[]
            histories[tag][i]=tuple(hist)
            prev=score[i-1]['b']if i and score[i]['di'] is not None else None
            e=position.get((tag,i))
            if e:
                assert e['strong']==r['downbeat'] and e['duration']==r['written'] and e['bass']==r['bass']
                pulse=median(periods[-6:]) if periods else .7
                assert abs(pulse-e['pulse'])<1e-5
                if not e['early'] and not e['held']:
                    keys=tuple(sorted(e['keys']))
                    args=(keys,r['bass'],r['written'],pulse,r['downbeat'],r['pulse'],r['marked'],TONICS[w],prev)
                    binary=e['kind']in ('compact','up')
                    older=any(i-16<=z['position']<i-4 for z in old)
                    long=e['available']>=.45
                    low=e['keys'][0]==keys[0]
                    rows.append(dict(tag=tag,i=i,args=args,binary=binary,y=int(e['kind']=='up'),
                        past=tuple(old),history=tuple(hist),manual=r['source']!='auto',long=long,
                        low=low,eligible=low and older and long,older=older,dyad=any(v[0]==2 for v in hist),
                        start=not any(v[0] for v in hist)))
                if not e['early']:old.append(e)
            # Commit this observation only after the current forecast inputs are frozen.
            a,b=round(1e6*r['on']),round(1e6*r['end'])
            items=[(key,(t-a)/1e6,(u-a)/1e6)for key,t,u in notes[:bisect_left(times,b)] if u>a]
            hist.append(entry60.observe(r['bass'],(b-a)/1e6,items))
            periods.append(r['seconds']/r['written'])
    assert sum(r['binary']for r in rows)==1834
    return rows,histories

def old_predictions(r,model):
    i=r['i']
    _,_,quarters,pulse,strong,*_=r['args']
    x=touch25.clock(quarters,pulse,strong)
    old=[touch25.observation(z['position'],z['kind'],z['width'],
            touch25.clock(z['duration'],z['pulse'],z['strong']),model)for z in r['past']]
    recent=[u for u in old if u[0]>=i-16]
    return {name:touch25.predict(x,i,history,method,model)['up']for name,method,history in (
        ('R025clock','clock',[]),('R025recent','recent',recent),('R025lag16','long',recent),('R025full','long',old))}

if __name__=='__main__':
    rows,h=examples()
    for w in range(1,6):
        sub=[r for r in rows if r['tag'][0]==w and r['binary']]
        print(w,len(sub),sum(r['y']for r in sub),{k:sum(r[k]for r in sub)for k in ('long','eligible','dyad','start')})

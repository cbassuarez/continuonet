"""Descriptive support only. Use onsets to define groups independent of release."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from observe159 import read,quant,pins,events,collect,sha

def filters(r):
    if not r.soon or not r.allChord or r.together==-10**8:return
    prev=r.index>int(r.size==2)
    incl='pair'if r.size==2 else 'triple'
    shape=('turn'if r.size==3 and r.a*r.b<0 else 'up'if r.b>0 else 'down')
    grouped=r.size==2 and r.a!=11
    again=bool(r.next&1)
    yield incl
    for k in (incl+'-'+shape,incl+'-multi'if grouped else incl+'-single'):
        yield k
        if prev:yield k+'-inside'
        if r.entry:yield k+'-entrance'
        if again:yield k+'-next'
        if not r.entry and not again:yield k+'-open'
    yield incl+'-pulse'+str(r.meter)
    if r.start:yield incl+'-bass'
    if r.stop:yield incl+'-toBass'
    if r.soon>=88000:yield incl+'-room'
    if r.soon<88000:yield incl+'-short'
    if r.gap<=108000:yield incl+'-fast'

def report(arm,width):
    rows=read(arm,width,True)
    bag=defaultdict(list)
    for r in rows:
        for k in filters(r):bag[k].append(r)
    out={}
    for k,g in sorted(bag.items()):
        repeats=[r for r in g if r.next&1]
        out[k]=dict(n=len(g),works=len({r.work for r in g}),players=len({r.player for r in g}),
            places=len({(r.work,r.site)for r in g}),entry=sum(r.entry for r in g),
            hold12=sum(r.left>=12000 for r in g),hold32=sum(r.left>=32000 for r in g),
            all32=sum(r.together>=32000 for r in g),all80=sum(r.together>=80000 for r in g),
            reset=len(repeats),tight=sum(r.soon<88000 for r in repeats),
            room32=sum(r.left>=32000 and r.soon-r.left>=56000 for r in repeats),
            oldMs=quant([r.left/1000 for r in g]),nextMs=quant([r.soon/1000 for r in g]))
    return out

def check(arm):
    # Replace actual key-up times. Only the release labels should depend on them.
    parts=collect.read()
    test=[(h,s,c,[(m,t,t+76000)for m,t,u in n])for h,s,c,n in parts]
    which={'fit':[1,2,3],'004':[4],'005':[5]}[arm]
    for width in (12,24,36):
        x=read(arm,width,True)
        y=list(events(test,which,width,True))
        assert len(x)==len(y)and all(a[:-3]==b[:-3]for a,b in zip(x,y))
        assert any(a[-3:]!=b[-3:]for a,b in zip(x,y))

def run(arm):
    check(arm)
    z={str(w):report(arm,w)for w in (12,24,36)}
    obj=dict(arm=arm,observations=pins(),analysis=sha(Path(__file__)),widths=z)
    path=D/(arm+'-roles.json')
    if path.exists():assert json.loads(path.read_bytes())==obj
    else:path.write_text(json.dumps(obj,sort_keys=True,indent=1)+'\n')
    for k in ['pair','pair-up','pair-down','pair-multi','pair-single-inside','triple','triple-up',
              'triple-down','triple-turn','triple-single-inside']:
        if k in z['24']:
            t=z['24'][k]
            print(arm,k,*[t[j]for j in ('n','places','players','entry','all32','all80','reset')])
if __name__=='__main__':run(sys.argv[1])

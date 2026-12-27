"""Find playable early strokes which leave the remaining physical schedule alone."""
from pathlib import Path
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel70 import *
def plan(n,seed):
    text=bars(A,B) if n==8 else bars(A,B,C,D2)
    return dict(base(text,1,seed),finish='C3*2 D3:6',continuation=dict(keep=n))
def source(n,seed):
    import reader
    from r024.strokes import strokes24
    from r070 import motif70
    cfg=plan(n,seed)
    p=reader.chains(**cfg)
    original=p['round024']['join29']['after']
    before,notes,_=motif70.prefix(original)
    if len(before)!=n:return
    for i in [2,4,3,0,1,5]:
        start,stop,_=before[i]
        if start%960:continue
        try:strokes24._group(p,i,'rise')
        except strokes24.Decline:continue
        x=motif70.pulse(notes,start)
        for mode in ('rise','alternate'):
            request=dict(mode=mode,event=i)
            q=reader.chains(**cfg,stroke=request)
            if not q['round024']['strokes24']['applied']:continue
            after=q['round024']['join29']['after']
            written,modified,_=motif70.prefix(after)
            if written!=before:continue
            y=motif70.pulse(modified,start)
            if x[1]==y[1]:continue
            def keep(state):
                a=state['body']['physical']
                return [r for r in a['rows']if not(start<=r['tick']-a['cut']<stop and r['track']==2)]
            if keep(original)!=keep(after):continue
            if original['body']['physical']['tempo']!=after['body']['physical']['tempo']:continue
            return dict(seed=seed,gesture=request,reference=start,pulses=[x,y],digest=[original['digest'],after['digest']])
def cues(n):
    count=Counter();selected=[]
    for seed in range(7310000+n*1000,7310000+n*1000+96):
        try:c=source(n,seed)
        except ValueError as e:count['error']+=1;print(str(e)[:68],flush=True);continue
        count['tried']+=1
        if c:
            print(n,seed,c['gesture'],c['pulses'],flush=True)
            selected.append(c);count[str(c['gesture']['event'])]+=1
            if len(selected)>=6 and len(count)>=4:break
        if count['tried']%10==0:print(n,count,flush=True)
    print(n,count,flush=True)
    (L/('cues'+str(n)+'.json')).write_text(json.dumps(selected,indent=1)+'\n')
if __name__=='__main__':
    earlier.init('070')
    cues(int(sys.argv[1]))

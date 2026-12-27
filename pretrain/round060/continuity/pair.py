"""Post hoc corresponding-region audit across two performances of the same prelude."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from control import *
def profile(ev,duration,step):
    periods=round(duration/step)
    A=np.zeros((periods,50),'f')
    for t,m,w,b in ev:
        if w>=.25 and b>.025:A[min(round(t/step),periods-1),m-42]+=float(w)**2
    # Smoothed rising-energy profile only, no transcription exported.
    axis=np.arange(-round(.18/step),round(.18/step)+1)
    win=np.exp(-.5*(axis*step/.062)**2)
    A=np.stack([np.convolve(s,win,'same') for s in A.T],axis=1).astype('f')
    return A/(.01+np.linalg.norm(A,axis=1,keepdims=True))
def tune(A,B):
    x,y=A.mean(0),B.mean(0)
    return int(max(range(-2,3),key=lambda lag:np.dot(np.roll(x,lag),y)))
def warp(A,B,step,shift):
    n,m=len(A),len(B)
    A=np.roll(A,shift,axis=1)
    jit=np.arange(-round(10/step),1+round(10/step))
    target=np.rint(np.arange(n)*((m-1)/(n-1))).astype(int)
    back=[]
    previous=np.full(m,np.inf,'f');previous[0]=0
    for k,row in enumerate(A):
        idx=target[k]+jit;idx=idx[(idx>=0)&(idx<m)]
        cost=1-np.sum(B[idx]*row,axis=1)
        paths=np.stack([previous[idx]+.2,previous[idx-1],previous[idx-2]+.2],axis=1)
        paths[idx==0,1:]=np.inf
        paths[idx==1,2]=np.inf
        best=np.argmin(paths,axis=1).astype('i1')
        back.append((int(idx[0]),best))
        previous.fill(np.inf)
        previous[idx]=cost+paths[np.arange(len(idx)),best]
    assert np.isfinite(previous[-1])
    j=m-1
    steps=[]
    for lo,backstep in reversed(back):
        steps.append(j);j-=int(backstep[j-lo])
    assert j==0
    return np.array(steps[::-1])*step
def match(seq,offset,ev,shift):
    matched=[]
    for (t,m,*_),pos in zip(seq,offset,strict=True):
        near=[row for row in ev if row[1]==m+shift and abs(row[0]-pos)<=.065 and (not matched or row[0]>matched[-1][0]+.035)]
        if near:matched.append(max(near,key=lambda row:row[2]-.8*abs(row[0]-pos)))
    return matched
def main():
    assert __debug__ and sys.dont_write_bytecode
    data=json.loads((D/'control.json').read_bytes())
    takes=list(recordings())
    a,b=takes[1],takes[2]
    first,second=a[-1],b[-1]
    p,dx=sound14.taps(first);q,dy=sound14.taps(second)
    left=[(s,c) for s,c in runs(p,.47,.5) if keep(metrics(first,s,c,masks(dx)))]
    assert len(left)==len(data['recordings'][1]['periods'])==5
    trials=[]
    for dt in (.025,.04):
        u,v=profile(p,len(first)/R,dt),profile(q,len(second)/R,dt)
        shift=tune(u,v)
        trials.append((dt,shift,warp(u,v,dt,shift)))
    assert trials[0][1]==trials[1][1]
    res=[]
    bank=[x for x in q if x[2]>=.30 and x[3]>.038]
    for (seq,cells),info in zip(left,data['recordings'][1]['periods'],strict=True):
        pos,alt=[[curve[round(t/dt)] for t,*_ in seq] for dt,_,curve in trials]
        err=float(st.median(abs(x-y) for x,y in zip(pos,alt)))
        offsets=[match(seq,[t+lag for t in pos],bank,shift) for lag in (0.,-.52,.52)]
        matched=offsets[0]
        item=dict(source=[info['start'],info['stop']],region=[round(float(pos[0]),3),round(float(pos[-1]),3)],
             n=len(seq),aligned=len(matched),minus=len(offsets[1]),plus=len(offsets[2]),
             warp_disagreement_ms=round(1000*err,2),passed=False)
        if len(matched)==len(seq):
            target=metrics(second,matched,cells,masks(dy))
            ok=(target['attacks']>=.85*len(seq) and target['rank2']>=.7*len(seq) and target['extra']<=1
                 and err<.05 and all(len(matched)>len(o) for o in offsets[1:]))
            item.update(passed=bool(ok),target=target,source_median=info['median'])
        res.append(item)
    out=dict(protocol=digest(D/'PAIR.md'),script=digest(Path(__file__)),prior=digest(D/'control.json'),
             source=a[0],paired=b[0],rows=res)
    write(D/'pair.json',out)
    for r in res:print(r)
if __name__=='__main__':main()

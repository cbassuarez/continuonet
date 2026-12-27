"""Local audio timing corroboration, offline and in memory only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from screen import *
import subprocess
import numpy as np
R=16000
def samples(source):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-threads','1','-i',str(source),'-ar',str(R),'-ac','1','-f','f32le','-'])
    return np.frombuffer(raw,'<f4')
def masks(offset):
    cols=np.arange(40,90)
    fundamental=440*np.exp2((cols-69+np.array(offset)[cols%12])/12)
    axis=np.arange(2049)*R/4096
    table=[]
    for j in range(1,9):
        p=j*fundamental
        width=np.maximum(13.,p*.005)
        dist=(axis[None,:]-p[:,None])/width[:,None]
        center=np.exp(-.5*dist**2)
        border=np.exp(-.5*(dist/2.6)**2)
        table.append((center/center.sum(1,keepdims=True).clip(1e-8)-border/border.sum(1,keepdims=True).clip(1e-8))*(p<6800)[:,None])
    return np.stack(table)
def corroborate(x,seq,mask):
    # Independent time cue uses a short-window broad spectral difference.
    margin=.32
    lo=max(0,round(R*(seq[0][0]-margin)))
    end=round(R*(seq[-1][0]+margin))
    y=x[lo:end];n=288;hop=32
    w=np.lib.stride_tricks.sliding_window_view(y,n)[::hop]
    v=np.abs(np.fft.rfft(w*np.hanning(n),512))[:,6:190]**.55
    rise=np.maximum(0,v[4:]-v[:-4]).sum(1)
    ticks=(lo+np.arange(len(rise))*hop+n//2+2*hop)/R
    local=np.flatnonzero((rise==np.lib.stride_tricks.sliding_window_view(np.pad(rise,7),15).max(1))&(rise>=np.quantile(rise,.66)))
    def match(z):
        choices=local[np.abs(ticks[local]-z)<=.018]
        return max(choices,key=lambda j:rise[j]) if len(choices) else None
    base=[a for a,*_ in seq]
    best=[match(t) for t in base]
    height=st.median([rise[j] for j in best if j is not None] or [0])
    def good(j):return j is not None and rise[j]>.28*height
    times=[float(ticks[j]) if good(j) else a for j,a in zip(best,base)]
    shifted=sum(good(match(a+.036)) for a in base)
    matched=sum(map(good,best))
    diff=[abs(t-a) for t,a,j in zip(times,base,best) if good(j)]
    extra=sum(times[0]<ticks[u]<times[-1] and rise[u]>.87*height and min(abs(ticks[u]-a) for a in times)>.033 for u in local)
    # A separate longer Fourier contrast of the event against its immediate past.
    rank=[]
    window=np.hanning(672)
    for a,row in zip(times,seq):
        c=round(a*R)
        if c<768 or c+768>len(x):rank.append(999);continue
        left,right=x[c-768:c-96],x[c+96:c+768]
        mag=np.abs(np.fft.rfft(np.stack([left,right])*window,4096))
        onset=(mag[1]-.88*mag[0]).clip(0)**.7
        h=(mask@onset).clip(0)
        score=(h/np.arange(1,9)[:,None]**.38).sum(0)*np.sqrt(h[:2].sum(0).clip(1e-7))
        rank.append(int((score>score[row[1]-40]).sum())+1)
    return dict(times=times,delta=diff,matched=matched,shifted=shifted,extra=extra,rank2=sum(v<=2 for v in rank),
                rank1=sum(v==1 for v in rank),rivals=sum(z[-1]>.72 for z in seq))
def assess(seq,cells,r):
    ts=r['times']
    groups=[(x,z) for x,y,d in cells for z in (y,)]
    legs={i for a,b in groups for i in range(a,b)}
    sign=[1 if b[1]>a[1] else -1 for a,b in zip(seq,seq[1:])]
    gaps=[round((z-x)*1000) for x,z in zip(ts,ts[1:])]
    turns=[i for i in range(1,len(gaps)) if sign[i]!=sign[i-1]]
    rest=[i for i,g in enumerate(gaps) if g>=1.5*st.median(gaps) and g-st.median(gaps)>=30]
    repeated=sum(a[2]==b[2] for a,b in zip(cells,cells[1:]))
    direction='same' if repeated==len(cells)-1 else 'reverse' if not repeated else 'mixed'
    n=len(ts)
    return dict(start=round(ts[0],3),stop=round(ts[-1],3),n=n,moves=len(cells),direction=direction,
        first_rise=cells[0][2]>0,up=sum(j>0 for _,_,j in cells),down=sum(j<0 for _,_,j in cells),
        high_rivals=r['rivals'],attacks=r['matched'],shifted=r['shifted'],median_error_ms=round(st.median(r['delta'] or [1])*1000,2),
        extra=r['extra'],rank1=r['rank1'],rank2=r['rank2'],
        median=st.median(gaps),short=min(gaps),long=max(gaps),lengthened=len(rest),turn_long=len(set(turns)&set(rest)),
        median_turn=st.median([gaps[i] for i in turns]) if turns else None,
        median_other=st.median([g for i,g in enumerate(gaps) if i not in turns]),
        median_sweep=st.median([gaps[i] for i in sorted(legs)]))
def trial(part='train',cut=.47,rivals=.5):
    for ident,item,info,source in inputs(part):
        cand=list(runs(info['events'],cut,rivals))
        if not cand:continue
        x=samples(source)
        mask=masks(info['offset'])
        for seq,cells in cand:
            print(ident,assess(seq,cells,corroborate(x,seq,mask)),flush=True)
if __name__=='__main__':trial()

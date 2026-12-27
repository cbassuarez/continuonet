"""Cross-check harmonic attacks against an independent, untuned broadband onset clock."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from find60 import *

def flux(x,a,b):
    # First-difference weighted high-frequency spectral flux in 20 ms windows.
    # 2 ms hop. Limit FFts to a local region, then normalize climaxes locally.
    d=max(0,int((a-.40)*s.RATE))
    z=x[d:int((b+.4)*s.RATE)]
    frames=np.lib.stride_tricks.sliding_window_view(z,320)[::32]
    sp=np.abs(np.fft.rfft(frames*np.hanning(320).astype('f'),512))[:,20:232]
    rise=np.maximum(0,sp[4:]**.5-sp[:-4]**.5)
    f=rise.sum(axis=1)
    f=np.convolve(f,np.array([1,2,3,2,1])/9,'same')
    def window(n):return np.lib.stride_tricks.sliding_window_view(np.pad(f,(n,n),mode='edge'),2*n+1)
    above=f-np.median(window(55),axis=1)
    peaks=(f==window(14).max(axis=1))&(above>.22*(window(92).max(axis=1)-np.median(window(55),axis=1)))
    return d/s.RATE+np.where(peaks)[0]*.002+.014

def clocks(x,r):
    ts=r[:,0]
    pulses=flux(x,ts[0],ts[-1])
    dist=np.abs(ts[:,None]-pulses[None,:])
    if not len(pulses):return 0,len(ts),0.,0.,ts
    z=pulses[dist.argmin(axis=1)]
    ok=np.abs(z-ts)<=.018
    extras=((pulses>=ts[0])&(pulses<=ts[-1])&(dist.min(axis=0)>.030)).sum()
    return int(ok.sum()),int(extras),round(1000*float(np.median(abs(z-ts))),1),round(1000*float(np.median(np.diff(z))),1),z
if __name__=='__main__':
    for k in DEV:
        x,e,shift=load(k)
        c=centers(e)
        rows=unique(candidates(c))
        for r in rows:
            print(k,describe(r),clocks(x,r)[:4],flush=True)

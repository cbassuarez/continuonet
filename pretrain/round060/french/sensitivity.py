"""Exploratory. Score two held near misses without admitting them to the locked test."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report import *

def alternate(x,r):
    # Higher threshold for the same unpitched detector. Recount peaks using
    # energy in a disjoint high band to expose ambiguous, missing transients.
    ts=r[:,0]
    d=max(0,int((ts[0]-.40)*s.RATE))
    y=x[d:int((ts[-1]+.4)*s.RATE)]
    frames=np.lib.stride_tricks.sliding_window_view(y,320)[::32]
    sp=np.abs(np.fft.rfft(frames*np.hanning(320).astype('f'),512))[:,122:232]
    f=np.maximum(0,sp[4:]**.5-sp[:-4]**.5).sum(axis=1)
    f=np.convolve(f,np.array([1,2,3,2,1])/9,'same')
    def window(n):return np.lib.stride_tricks.sliding_window_view(np.pad(f,(n,n),mode='edge'),2*n+1)
    baseline=np.median(window(55),axis=1)
    peaks=(f==window(14).max(axis=1))&(f-baseline>.30*(window(92).max(axis=1)-baseline))
    pulses=d/s.RATE+np.where(peaks)[0]*.002+.014
    if not len(pulses):return 0,0
    dist=np.abs(ts[:,None]-pulses)
    return int((dist.min(axis=1)<=.025).sum()),int(((pulses>=ts[0])&(pulses<=ts[-1])&(dist.min(axis=0)>.030)).sum())

def run():
    report=json.loads((D/'results.json').read_bytes())
    records=report['tracks']
    dev,=[k for k in DEV if records[k]['strict']]
    profile,=records[dev]['strict']
    out={}
    for k in (dev,*[k for k in HELD if records[k]['tentative']]):
        x,e,shift=load(k)
        pool=candidates(centers(e))
        picked=strict(x,pool) if k==dev else [r for r in unique(pool) if measure(x,r,shift)['probable']]
        r,=picked
        stats=measure(x,r,shift)
        assert stats==(profile if k==dev else records[k]['tentative'][0])
        assert stats['matched25']==len(r)
        match,extra=alternate(x,r)
        z=clocks(x,r)[-1]
        times,pitches,w,a=r.T
        gaps=np.diff(z)*1000
        proportions=abs(np.diff(pitches))>=3
        d=dict(lo=stats['from_s'],hi=stats['to_s'],alternate_25=match,alternate_extra=extra,
               at_least_three_semitones=int(sum(proportions)),skips_median_ms=round(float(np.median(gaps[proportions])),1),
               strong56=int((w>=.56).sum()),up=int((np.diff(pitches)>0).sum()),down=int((np.diff(pitches)<0).sum()),
               detector_gap_difference_ms=round(float(np.median(abs(gaps-1000*np.diff(times)))),2))
        if k!=dev:d['held_near_miss_log_mae']=checks(x,r,profile)
        print(k,d)
        out[k]=d
    (D/'sensitivity.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':run()

"""Test ongoing, wide, chord-like motion using two independent onset clocks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validate import *

def preserved(x,shift,r):
    # Restrict to energy peaks that grew distinctly at this attack,
    # separated from partials of the next dominant tone. Report persistence
    # of at least two such peaks after the next attack. No note-off estimate.
    t,m,*_=r.T
    f=440*np.exp2((m-69+shift[m.astype(int)%12])/12)
    rows=[]
    for j,(a,b) in enumerate(zip(t,t[1:])):
        if j+2<len(t) and t[j+2]-b<.055:continue
        if a<.050 or a+.048>b:continue
        def power(at):
            L=round(at*s.RATE)
            return np.abs(np.fft.rfft(x[L:L+576]*np.hanning(576),4096))
        pre,main,after=power(a-.044),power(a+.009),power(b+.013)
        chosen=[]
        for h in range(1,11):
            freq=h*f[j]
            if freq>5600 or min(abs(f[j+1]*np.arange(1,17)-freq))<70:continue
            d=round(freq*4096/s.RATE)
            pk=np.argmax(main[d-4:d+5])+d-4
            side=max(main[pk-14],main[pk+14])
            if main[pk]<max(3*pre[pk],2*side,.065*max(main)):continue
            left=max(after[pk-14],after[pk+14])
            chosen.append(after[pk]>=max(.2*main[pk],1.5*left,1.5*pre[pk]))
        if len(chosen)>=2:rows.append(sum(chosen)>=2)
    return len(rows),int(sum(rows))

def measure(x,r,shift):
    ts,p,w,a=r.T
    match,extras,err,med,z=clocks(x,r)
    close=np.abs(z-ts)<=.025
    independent=bool(all(np.diff(z)>0))
    strict=bool(independent and close.all() and extras==0 and err<=12)
    probable=bool(independent and close.mean()>=.85 and extras<=len(ts)*.25 and err<=13)
    u=z if close.all() and independent else ts
    gaps=np.diff(u)*1000
    blocks=np.array_split(gaps,3)
    dirs=np.sign(np.diff(p))
    sweeps=spans(p)
    up=sum(1 for i,j in sweeps if p[j]>p[i])
    support,ring=preserved(x,shift,np.stack([u,p,w,a],axis=1))
    # A shape is only a candidate. Confirm wider than a scale and
    # not merely alternating the same two chord tones.
    def typical(v):return round(float(np.median(v)),1) if len(v) else None
    if len(gaps)==0:raise ValueError
    return dict(harmonic=describe(r),from_s=round(float(u[0]),3),to_s=round(float(u[-1]),3),
        duration_s=round(float(np.ptp(u)),3),median_ms=typical(gaps),quartile_ms=np.quantile(gaps,[.25,.75]).round(1).tolist(),
        cv=round(float(np.std(gaps)/gaps.mean()),3),
        thirds_ms=[typical(v) for v in blocks],up_ms=typical(gaps[dirs>0]),down_ms=typical(gaps[dirs<0]),
        upward=up,downward=len(sweeps)-up,
        matched18=match,matched25=int(close.sum()),extra=extras,median_abs_error_ms=err,
        independent=independent,strict=strict,probable=probable,isolated=support,persist=ring)

def run(k):
    x,e,shift=load(k)
    hits=centers(e)
    pool=candidates(hits)
    loose=unique(pool)
    report=[measure(x,r,shift)for r in loose]
    strict_pool=[]
    for r in pool:
        match,extras,err,med,z=clocks(x,r)
        if not extras and err<=12 and all(np.diff(z)>0) and np.max(abs(z-r[:,0]))<=.025:
            strict_pool.append(r)
    subs=[measure(x,r,shift)for r in unique(strict_pool)]
    assert all(s['strict'] for s in subs)
    return dict(available_s=round(len(x)/s.RATE,3),events=len(hits),rows=report,strict_subruns=subs)

def scan(names):
    data={}
    for k in names:
        row=run(k)
        data[k]=row
        keep=[r for r in row['rows']if r['probable']]
        print(k,len(row['rows']),len(keep),len(row['strict_subruns']),[tuple(r[t] for t in ('from_s','to_s','median_ms','strict','matched25','extra','isolated','persist'))for r in keep],flush=True)
    return data
if __name__=='__main__':
    info=scan(DEV)
    (OUT/'exploration.json').write_text(json.dumps(info,indent=1,allow_nan=False))

"""Measure alternations from audio. No piano model and no supplied score.
All times seconds. Approximate MIDI pitches, preserving sounding pitch
relative to A440. Checking requires original audio, ffmpeg and numpy."""
from pathlib import Path
import numpy as np
from collections import Counter
import json,subprocess,sys,math,hashlib
from bisect import bisect_left, bisect_right
from statistics import median
RATE=16000;HOP=80;WIN=992;FFT=2048
STEP=HOP/RATE;PITCH=np.arange(46,89)

def audio(path):
    b=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar',str(RATE),'-f','f32le','-'])
    return np.frombuffer(b,dtype='<f4')

def tuning(x):
    # Locate a pitch grid using persistent local spectral peaks, modulo
    # the octave. Snap each class separately to respect temperaments.
    parts=x[:len(x)//4096*4096].reshape(-1,4096)[::max(1,len(x)//(4096*960))]
    sp=np.abs(np.fft.rfft(parts*np.hanning(4096).astype('f'),8192))
    p,q=np.where((sp[:,1:-1]>sp[:,:-2])&(sp[:,1:-1]>sp[:,2:])&(sp[:,1:-1]>.083*sp.max(1,keepdims=True)))
    q+=1;mask=(q>82)&(q<820);q=q[mask];p=p[mask]
    s=np.log(sp[p[:,None],q[:,None]+np.arange(-1,2)]+1.e-7)
    dx=.5*(s[:,0]-s[:,2])/(s[:,0]-2*s[:,1]+s[:,2]-1e-9)
    a=69+12*np.log2((q+dx)*RATE/FFT/4/440)
    mid=np.angle(np.mean(np.exp(a*2j*np.pi)))/(2*np.pi)
    key=np.rint(a-mid);out=[]
    for j in range(12):
        resid=(a-key)[(key%12==j)&(np.abs(a-key-mid)<.32)]
        out.append(float(np.median(resid)) if len(resid)>4 else float(mid))
    return np.array(out)
def bank(shift):
    f=440*np.exp2((PITCH-69+shift[PITCH%12])/12)
    freq=np.arange(FFT//2+1)*(RATE/FFT)
    # Shared tails contribute little when the harmonics are already
    # present. Divide odd and even partials for corroboration.
    weights=np.zeros((2,len(f),len(freq)))
    for h in range(1,10):
        ids=f*h
        width=np.maximum(9.,ids*.006)
        z=(freq[None,:]-ids[:,None])/width[:,None]
        side=np.exp(-.5*(z/2.6)**2)/2.6
        w=(np.exp(-.5*z*z)-side)/width[:,None]
        weights[h%2]+=w*(ids[:,None]<6400)/h**.32
    return weights.reshape(-1,len(freq)).astype('f').T
def taps(x):
    shift=tuning(x);W=bank(shift);frames=np.lib.stride_tricks.sliding_window_view(x,WIN)[::HOP]
    w=np.hanning(WIN).astype('f');out=[];level=[]
    for j in range(0,len(frames),2500):
        spec=np.abs(np.fft.rfft(frames[j:j+2500]*w,FFT))
        level.append(spec.sum(axis=1));out.append((spec**.67@W).reshape(-1,2,len(PITCH)))
    y=np.vstack(out);lvl=np.concatenate(level)
    # Rising harmonic energy over about 35 ms.
    d=y[7:]-y[:-7];a,b=d[:,0],d[:,1]
    strength=np.maximum(0,b+.80*a)*.60+.70*np.minimum(np.maximum(0,b),np.maximum(0,a))
    total=np.maximum(0,y[7:,1]+y[7:,0])
    strength=np.minimum(strength,total*.87)
    base=np.maximum(1e-9,np.quantile(strength,.99))
    pad=np.pad(strength.max(axis=1),(32,32))
    avg=np.lib.stride_tricks.sliding_window_view(pad,65).max(1)
    sn=strength/np.maximum(base*.39,avg)[:,None]
    peaks=np.lib.stride_tricks.sliding_window_view(sn,9,axis=0).max(2)
    u,v=np.where((sn[4:-4]==peaks)&(sn[4:-4]>.135))
    records=[];cut=.022*np.quantile(lvl[::1500],.8)
    for j,k in zip(u+4,v):
        if sn[j,k]<sn[j,max(k-2,0):k+3].max() or lvl[j+7]<cut:continue
        balance=float(min(a[j,k],b[j,k])/max(1e-7,a[j,k]+b[j,k]))
        records.append((round((int(j)+3.5)*STEP+WIN/2/RATE-.006,4),int(PITCH[k]),round(float(sn[j,k]),4),round(balance,3)))
    return records,shift
def extract(records,threshold=.29):
    # Take the best local peak in each short cluster. Quicker changes
    # in other registers stay available as independent voices.
    use=[q for q in records if q[2]>=threshold and q[3]>.017]
    ts=[q[0] for q in use];out=[]
    for j,(t,m,s,b) in enumerate(use):
        if any(z[2]>s and abs(z[1]-m)<=3 for z in use[bisect_left(ts,t-.032):bisect_right(ts,t+.032)]):continue
        out.append((t,m,s,b))
    ts=[q[0]for q in out];found=[]
    for j,(t,m,s,b) in enumerate(out):
        ids=[j];a=m
        for k in range(j+1,bisect_right(ts,t+9)):
            v,n,z,c=out[k]
            delta=v-out[ids[-1]][0]
            if delta>(.31 if len(ids)==1 else .235):break
            if abs(n-a)>3:continue
            if delta<.042 or abs(n-a) not in (1,2) or len(ids)>=2 and n!=out[ids[-2]][1]:break
            ids.append(k);a=n
        if len(ids)<4:continue
        seq=[out[i]for i in ids]
        dt=np.diff([q[0]for q in seq])
        if max(dt[1:])>2.5*min(dt[1:]) or median(dt)>.185:continue
        found.append(seq)
    # One owner per physical attack, reject simultaneous octave images.
    used=set();result=[]
    for seq in sorted(found,key=lambda v:(len(v),sum(z[2] for z in v)),reverse=True):
        if any((round(t/.005)+u,m%12)in used for t,m,*_ in seq for u in range(-4,5)):continue
        used.update((round(t/.005),m%12)for t,m,*_ in seq)
        ts=[q[0]for q in seq]
        result.append(dict(keys=[q[1]for q in seq],on=ts,gaps=[round(v-u,5)for u,v in zip(ts,ts[1:])],weight=round(median(q[2]for q in seq),3),balance=round(median(q[3]for q in seq),3)))
    return sorted(result,key=lambda q:q['on'][0])
def scan(filename):
    f=Path(filename);x=audio(f);ev,shift=taps(x)
    path=Path('corpus14/peaks');path.mkdir(exist_ok=True)
    data=dict(source=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),seconds=len(x)/RATE,offset=shift.tolist(),events=ev)
    (path/(f.stem+'.json')).write_text(json.dumps(data,separators=(',',':')))
    print(f.name,len(ev),[(k,len(extract(ev,k)))for k in [.21,.29,.41]],flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:list(pool.map(scan,sys.argv[1:]))

def strong(events,cut=.53,relative=.77):
    # Ambiguous competing fundamentals can imitate a rapid alternating
    # voice. Retain dominant events only and count no attack twice.
    ts=[x[0] for x in events];filtered=[]
    for a,p,w,b in events:
        if w<cut or b<.05:continue
        around=events[bisect_left(ts,a-.024):bisect_right(ts,a+.024)]
        if w<relative*max(x[2]for x in around):continue
        filtered.append((a,p,w,b))
    rows=extract(filtered,cut)
    claimed=set();result=[]
    for q in sorted(rows,key=lambda r:(len(r['keys']),r['weight']),reverse=True):
        if any(round(t/STEP)+j in claimed for t in q['on'] for j in range(-4,5)):continue
        if min(q['keys'])<51 or min(q['gaps'])<.049 or q['weight']<.68:continue
        if any(abs(a-b)>.095 for a,b in zip(q['gaps'][1:],q['gaps'][2:])):continue
        claimed.update(round(t/STEP)for t in q['on']);result.append(q)
    return sorted(result,key=lambda r:r['on'][0])

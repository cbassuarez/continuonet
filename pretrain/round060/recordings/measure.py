"""Extract anonymous timing statistics from the local, catalogued recordings.
Keep all audio, per-key observations and onset lists in memory only.
"""
from pathlib import Path
import hashlib, subprocess, json
import numpy as np

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[2]/'local'
ROOT = LOCAL/'work/v15'
TRAIN = ['i15_71668','i15_71639']
VALID = ['w15_a3_11','w15_a2_01','w15_a3_05','w15_a3_15','w15_a2_16']
CONTRAST = ['i15_71697']
RATE = 16000
HOP = .0025

def source(k):
    b=ROOT/'corpus15'/('imslp' if k.startswith('i') else 'commons')
    path=next(b.glob(k+'.*'))
    ref=json.loads((b/'index.json').read_bytes())[k]
    peaks=json.loads((ROOT/'corpus14/peaks'/(k+'.json')).read_bytes())
    assert ref['instrument']=='harpsichord'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==ref['sha256']==peaks['sha256']
    data=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar',str(RATE),'-f','f32le','-'])
    return np.frombuffer(data,dtype='<f4'),np.array(peaks['events']),{key:ref[key] for key in ('work','player','license','seconds','sha256','url')}

def transients(x):
    # Independently find bright broadband plucks. Positive change in four
    # frequency bands vs 7.5 ms ago (20ms Hann frames, 2.5ms steps).
    frames=np.lib.stride_tricks.sliding_window_view(x,320)[::40]
    w=np.hanning(320).astype('f')
    z=[]
    for j in range(0,len(frames),4096):
        s=np.abs(np.fft.rfft(frames[j:j+4096]*w))
        z.append(s[:,24:150])
    f=np.concatenate(z)
    floor=np.quantile(f[::27],.8,axis=0)*.7+f.mean()*.05
    r=np.log1p(f/floor)
    d=np.maximum(0,r[3:]-r[:-3])
    bands=np.stack([b.mean(1) for b in np.split(d,[14,36,74],1)],axis=1)
    score=np.sort(bands,axis=1)[:,1:3].mean(1)
    smooth=np.convolve(score,[.25,.5,.25],mode='same')
    # Cut relative to both the whole recording and the local performance.
    near=np.lib.stride_tricks.sliding_window_view(np.pad(smooth,80),161).max(1)
    norm=smooth/np.maximum(np.quantile(smooth,.98)*.60,near)
    peaks=np.lib.stride_tricks.sliding_window_view(np.pad(smooth,12),25).max(1)
    loc=np.flatnonzero((smooth==peaks)&(norm>=.23))
    return (loc+5.5)*HOP,norm[loc]

def match(t,clock):
    i=np.searchsorted(clock,t).clip(1,len(clock)-1)
    return i-(np.abs(clock[i]-t)>np.abs(clock[i-1]-t))

def attacks(peaks,clock,height):
    peaks=peaks[(peaks[:,2]>=.27)&(peaks[:,3]>.022)]
    ts=peaks[:,0]
    s=peaks[:,2]*(.76+.7*peaks[:,3])
    # Pick one leading pitch per cluster. Record strong competitors.
    keep=[]; other=[]
    for i,(a,b) in enumerate(zip(ts.searchsorted(ts-.028),ts.searchsorted(ts+.028))):
        if s[a:b].argmax()+a!=i:continue
        keep.append(i)
        other.append(max([0]+[s[j]/s[i] for j in range(a,b) if abs(peaks[j,1]-peaks[i,1])>=2 and abs(peaks[j,1]-peaks[i,1])!=12]))
    t,p,h,_=peaks[keep].T
    idx=match(t,clock)
    return dict(t=t,p=p,h=h,other=np.asarray(other),att=clock[idx],mag=height[idx],diff=clock[idx]-t)

def movements(a):
    # Each run is monotone, with at least two skips. Consecutive runs
    # may share a turn or restart immediately after a larger return.
    d=np.diff(a['p']);g=np.diff(a['t'])
    ok=(g>=.038)&(g<=.27)&(abs(d)>=1)&(abs(d)<=9)
    runs=[];j=0
    while j<len(d):
        if not ok[j]:
            j+=1;continue
        i=j
        while j<len(d) and ok[j] and d[i]*d[j]>0:j+=1
        dist=np.abs(d[i:j])
        if j-i>=3 and dist.sum()>=8 and (dist>=3).sum()>=2 and dist.mean()>=2.6:
            runs.append((i,j))
    groups=[]
    for i,j in runs:
        if groups and i-groups[-1][-1][1]<=1 and g[i-1]<=.27:
            groups[-1].append((i,j))
        else:groups.append([(i,j)])
    return runs,[q for q in groups if len(q)>=2 or q[0][1]-q[0][0]>=5]

def survey(k):
    x,peaks,ref=source(k)
    clock,height=transients(x)
    a=attacks(peaks,clock,height)
    runs,groups=movements(a)
    print(k,len(clock),len(a['t']),len(runs),len(groups))
    def info(ii):
        t=a['t'][ii]
        print(len(t),'lag',np.round(np.percentile(a['diff'][ii]*1000,[10,25,50,75,90]),1),'near',np.round([np.mean(abs(clock[match(t+y,clock)]-t-y)<=.012) for y in [-.03,0,.03]],3),'ambiguity',round(np.mean(a['other'][ii]>.78),3))
    info(slice(None))
    if groups:info(np.hstack([np.arange(q[0][0],q[-1][1]+1) for q in groups]))
    for q in sorted(groups,key=lambda q:q[0][0]-q[-1][1])[:12]:
        i,j=q[0][0],q[-1][1];r=slice(i,j+1)
        print('%.2f-%.2f'%(a['t'][i],a['t'][j]),len(q),j-i+1,round(np.median(np.diff(a['t'][r]))*1000),round(np.mean(abs(a['diff'][r])<=.012),2),round(np.mean(a['other'][r]>.78),2))

if __name__=='__main__':
    for k in TRAIN:survey(k)

def comb(x,clock,k,shift=None):
    # Re-estimate the leading pitch at every independent transient. Compare
    # equal windows on each side, reducing shared resonance. Harmonic support
    # includes the bottom of the keyboard, omitted from the V15 trill pass.
    if shift is None:shift=np.array(json.loads((ROOT/'corpus14/peaks'/(k+'.json')).read_bytes())['offset'])
    keys=np.arange(33,92)
    freq=440*np.exp2((keys-69+shift[keys%12])/12)
    harmonics=np.arange(1,10)
    f=freq[:,None]*harmonics
    w=np.hanning(800).astype('f')
    centers=np.rint(clock*RATE).astype(int)
    def windows(start):
        y=np.pad(x,960)
        a=np.lib.stride_tricks.sliding_window_view(y,800)[centers+960+start]
        return np.abs(np.fft.rfft(a*w,2048))
    pre=windows(-824)
    post=windows(16)
    gain=np.maximum(0,post**.7-pre**.7)
    bins=np.rint(np.minimum(f*(2048/RATE),1000)).astype(int)
    # Contrast each partial with lateral bands ~39Hz out.
    gain=np.maximum(0,gain[:,bins]-.4*(gain[:,bins-5]+gain[:,bins+5]))
    gain*=((f<7300)*harmonics**(-.27))
    odd=gain[:,:,::2].sum(2)
    even=gain[:,:,1::2].sum(2)
    s=odd+.65*even+np.minimum(odd,even)
    i=s.argmax(1); best=s[np.arange(len(i)),i]
    s[np.abs(np.arange(len(keys))[None,:]-i[:,None])<=1]=0
    return keys[i],s.max(1)/(best+1e-6)

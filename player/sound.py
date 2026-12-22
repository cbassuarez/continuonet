"""One 8-foot pluck and the recorded key return. Timing in seconds."""
from pathlib import Path
import numpy as np
from instrument import render as r
import midi
import json
from functools import lru_cache

def tune():
    """Reset the cache for the fixed A415 quarter-comma keyboard."""
    r.stats={};r.matches=[];r.damped=[]
    r.sample.cache_clear()
    envelope.cache_clear()

@lru_cache(None)
def envelope(m):
    x=r.sample('harpsichord',m)
    w=r.frames(.04)
    p=(x[:len(x)//w*w].reshape(-1,w,2)**2).mean(axis=(1,2))
    p=np.convolve(np.pad(p,1,mode='edge'),[.25,.50,.25],mode='valid')
    return 10*np.log10(p/p.max()+1e-14)

def loss(m,age):
    if age<0:return 0
    env=envelope(m)
    return float(-env[min(int(age/.04),len(env)-1)])

def decay(m,db=16):
    e=envelope(m)
    return next((i*.04 for i in range(5,len(e)-3) if max(e[i:i+4])<-db),len(e)*.04)

def room(x):
    # Early reflections and a quiet, decorrelated decay. Overlap-add FIR.
    n=r.frames(1.4); t=np.arange(n)/r.SR
    rng=np.random.default_rng(725)
    y=x.copy()
    for c in (0,1):
        z=rng.standard_normal(n)*(t>.038)*np.exp(-t*6.908/1.82)
        z=np.convolve(z,[.18,.32,.32,.18],mode='same')
        z*=.28/np.linalg.norm(z)
        for delay,gain in [(0.016,.11),(.034,.082),(.047,.067),(.061,.051)]:
            z[r.frames(delay+.0027*rng.random())]+=gain
        size=2**18; block=size-n+1; ir=np.fft.rfft(z,n=size)
        for start in range(0,len(x),block):
            a=x[start:start+block,c]*.74+x[start:start+block,1-c]*.26
            part=np.fft.irfft(np.fft.rfft(a,n=size)*ir,n=size)
            y[start:start+size,c]+=part[:len(y[start:start+size])]
    y[-4410:]*=np.linspace(1,0,4410)[:,None]
    return y

def export(name,notes,title):
    midi.BPM=60
    path=Path('listening')/name
    midi.midi(notes,path.with_suffix('.mid'))
    x=r.mix(notes,['harpsichord'],60)
    x+=.50*r.mix(notes,['release'],60)
    x=room(x)
    level,peak=r.meter(x)
    gain=min(-19.5-level,-2.5-peak)
    x*=10**(gain/20)
    args,buf=r.audio(x)
    r.ff('-y',*args,'-b:a','256k','-metadata',f'title={title}',str(path.with_suffix('.mp3')),data=buf)
    out=r.ff('-i',str(path.with_suffix('.mp3')),'-ac','2','-ar','44100','-f','f32le','-')[0]
    x=np.frombuffer(out,'<f4').reshape(-1,2)
    loud,dbtp=r.meter(x)
    assert np.isfinite(x).all() and dbtp<-1
    return dict(seconds=round(len(x)/r.SR,4),LUFS=loud,dBTP=dbtp,events=len(notes))

if __name__=='__main__':
    tune()
    print({m:[decay(m,t) for t in (8,12,16,20,24,30)] for m in (43,50,55,58,62,67,70)})

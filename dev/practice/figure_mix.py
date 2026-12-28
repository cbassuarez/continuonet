"""Measure note bands in the actual stereo five-D opening. No new render.

Use .venv/bin/python -IB dev/practice/figure_mix.py. These are energy
comparisons in the recording, not isolated instruments or listening labels.
"""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import wave
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k]='1'
import numpy as np

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local/instrument_practice/figure'
KEYS=[50,62,65,57]
SR=44100
HOP=.025


def targets():
    js="import {frequency} from './strings.js'; console.log(JSON.stringify(%s.map(frequency)))"%KEYS
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=HERE))


def pitches(freq,partial):
    # D4 coincides with the second partial of D3. Count the pair once
    # against A/F. Reject any close partial shared by different classes.
    tones=[]
    for key,hz in zip(KEYS,freq):
        for n in range(1,partial+1):
            f=n*hz
            if any(abs(f-v)<.01 for _,v in tones):
                continue
            if any(k%12!=key%12 and abs(f-round(f/u)*u)<34 for k,u in zip(KEYS,freq)):
                continue
            tones.append((key%12,f))
    return tones


def measure(pcm,cut,tones,width):
    n=round(width*SR)
    taper=np.hanning(n)
    centers=np.array([f for _,f in tones])
    # A sine of unit peak gives a mean power of .5 per channel.
    probe=np.exp(-2j*np.pi*centers[:,None]*np.arange(n)/SR)*(taper/taper.sum())
    times=np.arange(0,cut-width,HOP)
    power=[]
    for start in np.rint(times*SR).astype(int):
        result=probe@pcm[start:start+n]
        power.append((np.abs(result)**2).sum(axis=1))
    p=np.array(power)
    groups=np.array([k for k,_ in tones])
    return times+width/2,np.array([10*np.log10(np.maximum(1e-15,p[:,groups==k].sum(axis=1)))
                                 for k in (2,5,9)])


def spans(mask,times,r):
    edges=np.flatnonzero(np.diff(np.r_[0,mask,0]))
    result=[]
    for a,b in edges.reshape(-1,2):
        lo=round(float(times[a]-HOP/2),5)
        hi=round(float(times[b-1]+HOP/2),5)
        result.append(dict(start=lo,stop=hi,duration=round(hi-lo,4),
                       bar=int(np.searchsorted(r['bass'],lo,side='right'))))
    return dict(seconds=round(float(mask.sum())*HOP,4),
                longest=max(result,key=lambda x:x['duration'],default=None),
                runs=[x for x in result if x['duration']>=.2])


def summary(times,db,r,floor):
    d,f,a=db
    return dict(fifthOverD=spans((a>floor)&(a>d+12),times,r),
                thirdBelowBoth=spans((np.minimum(a,d)>floor)&(f<np.minimum(a,d)-12),times,r),
                simultaneous=spans((np.maximum.reduce(db)>floor)&(a>=np.maximum(d,f)-12)
                                    &(f>=np.maximum(d,a)-12),times,r))


def analyze(level,freq):
    path=LOCAL/'8854'/f'pedal-{level}'
    r=json.loads(path.with_suffix('.json').read_bytes())
    raw=path.with_suffix('.wav')
    assert r['session'].startswith('26f33c979868') and sha256(raw.read_bytes()).hexdigest()==r['voice']['sha256']
    assert r['config']['seed']==71111 and r['config']['florid']==level/100
    assert r['cut']==r['bass'][5] and set(n[0] for n in r['notes'])==set(KEYS)
    with wave.open(str(raw)) as w:
        assert (w.getsampwidth(),w.getframerate(),w.getnchannels())==(2,SR,2)
        pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768.
    windows=[]
    for width in (.1,.15):
        for part in (1,4):
            tones=pitches(freq,part)
            times,db=measure(pcm,r['cut'],tones,width)
            out={str(floor):summary(times,db,r,floor) for floor in (-58,-55,-52)}
            x=out['-55']
            print(level,width,part,[(k,v['seconds'],v['longest']) for k,v in list(x.items())[:2]])
            windows.append(dict(width=width,maxPartial=part,tones=tones,analysis=out))
    return dict(level=level,recording=r['voice']['sha256'],duration=r['cut'],session=r['session'],
                notes=r['notes'],bass=r['bass'],windows=windows)


if __name__=='__main__':
    freq=targets()
    # Verify against a unit sine pair and channel reversal, without
    # constructing a performable output or using any reference recording.
    test=np.sin(2*np.pi*freq[3]*np.arange(SR//2)/SR)
    for part in (1,4):
        band=pitches(freq,part)
        _,db=measure(np.stack([test,-test],axis=1),.5,band,.1)
        assert np.all(abs(db[2]+3.0103)<.01) and db[:2].max()<-45
    report=dict(midi=KEYS,frequency=freq,hop=HOP,
                scope='stereo mixture only, same D3 D4 F4 A3 opening, no separated voices',
                readings=[analyze(i,freq) for i in (0,25,50,75,100)])
    dest=LOCAL/'mix'
    dest.mkdir(exist_ok=True)
    (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')

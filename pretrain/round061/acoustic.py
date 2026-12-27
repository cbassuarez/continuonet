"""Look for each fresh key in the recorded signal using positive spectral changes."""
from pathlib import Path
from hashlib import sha256
import json, wave
import numpy as np
D = Path(__file__).resolve().parent
L = D.parents[1]/'local/round061'
read=lambda p: json.loads(p.read_bytes())
audio=read(D/'audio.json')
forms=[read(L/('takes-player-'+read(D/name)['checkpoint'][:12])/'source.json')['takes']
       for name in ('before.json','takes.json')]

def flux(x):
    # Sliding spectra every 2 ms. Compare to the one 6 ms before. No
    # score pitch, attack time, sample or loudness label enters this step.
    n,step=768,88
    frames=np.lib.stride_tricks.sliding_window_view(x,n)[::step]
    y=np.abs(np.fft.rfft(frames*np.hanning(n),axis=1))
    positive=np.maximum(0,y[3:]-y[:-3]).sum(axis=1)
    return ((np.arange(len(positive))+3)*step+n/2)/44100, positive

def pair(v):
    key=v['name']
    name='continuonet-'+key
    path=L/(name+'.wav')
    assert sha256(path.read_bytes()).hexdigest()==audio['files'][name]['sha256']
    with wave.open(str(path)) as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(44100,2,2)
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2).astype(float)
    assert np.max(abs(data))<32767
    samples=data/32768
    size=(len(samples)-round(.65*44100))//2
    assert not samples[size:-size].any()
    before,after=samples[:size],samples[-size:]
    diff=after-before
    def rms(a):return float(np.sqrt(np.mean(a**2)))
    start,stop=[round((v[k]-v['start'])*44100) for k in ('from','to')]
    reference=rms(diff[:start-2205]) if start>2205 else None
    report=dict(preceding=reference,region=rms(diff[start:stop]),relative=rms(diff[start:stop])/rms(after[start:stop]))
    if reference is not None:assert report['region']>25*reference
    assert abs(report['relative']-v['target']['relative'])<.0001
    if key in ('bass','thirds'):return report
    def notes(tag):return forms[1][tag+'-r061-'+key]['take']['notes']
    old=notes('source')
    changed=[a-v['start'] for m,a,b,o in notes('return')if [m,a,b,o]not in old]
    # Apply the identical detector in both arms. Compare each restrike against
    # the unchanged arm at its exact time and the local gap midpoint.
    def peaks(x):
        t,s=flux(x.mean(axis=1))
        def level(a):
            l,r=np.searchsorted(t,[a-.006,a+.019])
            return max(s[l:r])
        return np.array([level(a)for a in changed]),np.array([level((a+b)/2) for a,b in zip(changed,changed[1:])])
    m=3 if key=='short' else 2
    earlier=peaks(before)[0][m:]
    strikes,other=peaks(after)
    second=strikes[m:]
    report.update(restrikes=len(second),strongerThanOriginal=int((second>earlier).sum()),
        strongerThanMidpoint=int((second>other[m-1:]).sum()),ratioToOriginal=round(float(np.median(second/earlier)),2),
        ratioToMidpoint=round(float(np.median(second/other[m-1:])),2))
    return report
stats={v['name']:pair(v)for v in audio['windows']}
print(stats)
(D/'acoustic.json').write_text(json.dumps(stats,indent=1)+'\n')

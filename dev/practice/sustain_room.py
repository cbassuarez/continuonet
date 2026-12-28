"""Check the *new* period too. A single extension still repeats recorded sound."""
from pathlib import Path
from hashlib import sha256
import json
import math
import os
import sys
import wave
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

ROOT=Path(__file__).resolve().parents[2]/'local/instrument_practice/sustain/listen'
FS=44100


def clip(name,port):
    path=ROOT/port/name
    data=json.loads(path.with_suffix('.json').read_bytes())
    file=path.with_suffix('.wav')
    assert sha256(file.read_bytes()).hexdigest()==data['voice']['sha256']
    with wave.open(str(file)) as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(FS,2,2)
        y=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768.
    return y,data['voice']['strokes']


def repeat(y,start,end,period):
    i=np.arange(math.ceil(start*FS),math.floor(end*FS))
    assert len(i)>FS*.08 and i[0]>period*FS
    q=i-period*FS
    k=np.floor(q).astype(int)
    f=(q-k)[:,None]
    prior=(1-f)*y[k]+f*y[k+1]
    now=y[i]
    return dict(correlation=round(float((now*prior).sum()/
                np.sqrt((now*now).sum()*(prior*prior).sum())),5),
                residualDb=round(float(10*np.log10(np.sum((now-prior)**2)/np.sum(now**2))),3))


def main(port):
    rows=[]
    for name in ('leonarda','romanesca','d2'):
        before,a=clip(name,'8855')
        after,b=clip(name,port)
        for u,v in zip(a,b,strict=True):
            info=v['body']['restored']
            if not info or not info['extension'] or not u['solo']:
                continue
            rate=u['body']['rate']
            when=u['on']+(info['seam']+info['width']-u['body']['offset'])/rate
            delay=info['extension']/rate
            # Exclude the entire crossfade on the original and repeat.
            # Sound after the copied part is new, up to the release search.
            stop=when+delay-info['width']/rate
            assert stop < u['release']['at']
            pair=[repeat(y,when,stop,delay) for y in (before,after)]
            # A transient test. Compare the strongest first difference in
            # each 8 ms neighborhood to the preceding and following 40 ms.
            ratios=[]
            for t in (when-info['width']/rate,when):
                d=np.abs(np.diff(after[round((t-.044)*FS):round((t+.044)*FS)],axis=0))
                w=round(.04*FS)
                ratios.append(round(float(d[w:-w].max()/max(d[:w].max(),d[-w:].max())),4))
            rows.append(dict(name=name,index=u['i'],lag=round(delay,6),pureSeconds=round(stop-when,6),
                        playerTime=round(when,6),seamPeakRatios=ratios,
                        control=pair[0],trial=pair[1]))
            print(name,u['i'],round(delay,4),pair[0]['correlation'],pair[1]['correlation'],ratios)
    (ROOT/port/'extension.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':
    main(str(int(sys.argv[1])) if len(sys.argv)>1 else '60140')

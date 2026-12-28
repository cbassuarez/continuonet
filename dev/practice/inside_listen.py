"""Make short A/B excerpts from the actual recorded viol player renders.

Use the first active bow and enough context to hear the next attack.
Preserve the gain of both renders through the comparison. Fade only the cut.
"""
from hashlib import sha256
import json
from pathlib import Path
import wave

import numpy as np

ROOT=Path(__file__).resolve().parents[2]/'local/instrument_practice/inside'
SR=44100


def take(folder, port, name):
    spec=json.loads((folder/str(port)/'report.json').read_text())
    run,=[r for r in spec['runs'] if r['voice']['name']==name]
    path=folder/str(port)/(name+'.wav')
    assert sha256(path.read_bytes()).hexdigest()==run['voice']['sha256']
    with wave.open(str(path),'rb') as f:
        assert (f.getnchannels(),f.getframerate(),f.getsampwidth())==(2,SR,2)
        pcm=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)
    return run,pcm


def excerpt(name, duration):
    folder=ROOT/'strozzi' if name=='strozzi' else ROOT
    a,x=take(folder,8854,name)
    b,y=take(folder,8852,name)
    assert a['fresh']['config']==b['fresh']['config']
    assert a['fresh']['bass']==b['fresh']['bass']
    assert a['fresh']['proposal']==b['fresh']['proposal']
    assert x.shape==y.shape
    change,=b['comparison']['changes']
    assert change['rejoin']+.5<duration
    stop=round(SR*duration)
    pause=round(SR*.6)
    fade=round(SR*.12)
    pair=np.zeros((stop*2+pause,2),'<i2')
    for t,pcm in [(0,x),(stop+pause,y)]:
        segment=pair[t:t+stop]
        segment[:]=pcm[:stop]
        curve=.5+.5*np.cos(np.linspace(0,np.pi,fade))
        segment[-fade:]=np.rint(segment[-fade:]*curve[:,None])
    assert np.array_equal(x[:stop-fade],pair[:stop-fade])
    assert np.array_equal(y[:stop-fade],pair[stop+pause:-fade])
    path=folder/(name+'-short.wav')
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pair.tobytes())
    start=(stop+pause)/SR
    return dict(file=path.name, sha256=sha256(path.read_bytes()).hexdigest(),
                before=a['voice']['sha256'], after=b['voice']['sha256'], trial=start,
                leave=start+change['lift'], back=start+change['rejoin'])


if __name__=='__main__':
    report=[excerpt('strozzi',6.4),excerpt('whole',4.4),excerpt('compound',3.4)]
    print(json.dumps(report,indent=1))
    (ROOT/'excerpts.json').write_text(json.dumps(report,indent=1)+'\n')

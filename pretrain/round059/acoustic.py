"""Look for each fresh key in the recorded signal using positive spectral changes."""
from pathlib import Path
from hashlib import sha256
import json, wave
import numpy as np
D = Path(__file__).resolve().parent
L = D.parents[1]/'local/round059'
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

def compare(clip,form):
    name='continuonet-'+clip['name']
    file=L/(name+'.wav')
    assert sha256(file.read_bytes()).hexdigest()==audio['files'][name]['sha256']
    with wave.open(str(file)) as f:
        assert f.getframerate()==44100 and f.getnchannels()==2 and f.getsampwidth()==2
        samples=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)
    assert np.abs(samples.astype(float)).max()<32767
    t,strength=flux(samples.astype(float).mean(axis=1)/32768)
    take=forms[form]['source-r059-'+clip['id']]['take']
    lo,hi=clip['windows'][form]
    # Omit the leading attack and the preparation. Include subsequent
    # upper strikes away from a new bass. Isolate the named gesture.
    label=clip['name'].split('-')[0]
    if label=='wave':
        onset=[a for m,a,b,_ in take['notes'] if a<take["bass"][3] and m>50]
    elif label=='ending':
        onset=[a for m,a,b,_ in take['notes'] if a>take['bass'][-1]+.19 and m>=48]
    elif label=='trill':
        onset=[a for m,a,b,_ in take['notes'] if take['bass'][4]<=a<take['bass'][5] and m in (69,70)]
    else:
        onset=[a for m,a,b,_ in take['notes'] if a<take['bass'][1] and m in (70,72)]
    expected={'wave':(54,78),'opening':(10,10),'trill':(9,9),'ending':(8,10)}
    assert len(onset)==expected[label][form],(label,len(onset))
    assert lo<=min(onset) and max(onset)<hi
    def peak(at):
        a=at-lo+form*clip['second']
        start,end=np.searchsorted(t,[a-.006,a+.019])
        return float(max(strength[start:end]))
    pairs=[(peak(a),peak((prev+a)/2)) for prev,a in zip(onset,onset[1:])
           if all(abs(a-u)>.03 and abs((prev+a)/2-u)>.03 for u in take['bass'])]
    on,off=np.asarray(pairs).T
    return dict(upper=len(onset),checked=len(pairs),stronger=int(sum(on>off)),
                ratio=round(float(np.median(on)/np.median(off)),3))

rows={v['name']:[compare(v,j) for j in range(2)] for v in audio['windows'] if 'second' in v}
print(rows)
(D/'acoustic.json').write_text(json.dumps(rows,indent=1)+'\n')

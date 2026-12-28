"""Level-matched native R172 studies from local recorded keys, first room only."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import subprocess,wave,json
import numpy as np
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
SITE=ROOT.parent/'cbassuarez.github.io/public/labs/continuonet'
L=ROOT/'local/round169/secondary';BANK=SITE/'samples'
SR=44100
def sha(b):return sha256(b).hexdigest()
def pins():
    source=json.loads((ROOT/'pretrain/round024/samples/results.json').read_bytes())
    files={p.stem:sha(p.read_bytes())for p in BANK.glob('*.mp3')}
    assert sha(json.dumps(files,sort_keys=True).encode())==source['inventory']['mp3_fingerprint']
    for file in (SITE/'instrument.json',SITE/'audio.js',BANK/'room.flac'):
        assert sha(file.read_bytes())==source['sha256'][file.name]
    return json.loads((SITE/'instrument.json').read_bytes())['keys']
keys=pins()
@lru_cache(80)
def decode(name,rate=1.):
    cmd=['ffmpeg','-loglevel','error','-nostdin','-threads','1','-filter_threads','1','-i',str(BANK/name)]
    cmd+=['-af',f'asetrate={round(SR*rate)},aresample={SR}:filter_size=64','-ac','2','-f','f32le','-']
    raw=subprocess.check_output(cmd)
    return np.frombuffer(raw,dtype='<f4').reshape(-1,2)
def sample(x,start,m,rank,gain=1.,stop=None):
    key=keys[str(m)];name,rate,db=key[rank]
    data=decode(name+'.mp3',rate)
    a=round(SR*start)
    n=min(len(data),len(x)-a)
    if stop is not None:n=min(n,round((stop+.35)*SR)-a)
    if n<=0:return
    time=np.arange(n)/SR
    level=np.minimum(1.,time/.0004)*gain*10**(db/20)
    if stop is not None:
        tau=np.interp(m,[42,74],[.052,.026])
        level*=np.exp(-np.maximum(0.,time+start-stop)/tau)
    x[a:a+n]+=data[:n]*level[:,None]
def render(row,lo,hi):
    assert row['registration']==dict(rank='8',from_event=0)
    end=round(hi*SR)
    x=np.zeros((end,2))
    for n in row['contacts']:
        m=n['pitch'];a=n['on_ms']*.001;b=n['off_ms']*.001
        if a>=hi:continue
        sample(x,a,m,'harpsichord',stop=b)
        if b<hi:sample(x,b,m,'release',.36)
    # Preserve the original site's crossfeed and measured first room.
    y=x.copy();ir=decode('room.flac')
    width=1<<(len(x)+len(ir)-2).bit_length()
    for channel in (0,1):
        z=.74*x[:,channel]+.26*x[:,1-channel]
        v=np.fft.rfft(z,n=width)*np.fft.rfft(ir[:,channel],n=width)
        y[:,channel]+=np.fft.irfft(v,n=width)[:len(x)]
    y=y[round(lo*SR):]
    if lo>0:y[:round(.03*SR)]*=np.linspace(0,1,round(.03*SR))[:,None]
    y[-round(.16*SR):]*=np.linspace(1,0,round(.16*SR))[:,None]
    return y
def main():
    records={}
    for name,lo,hi in [('Cm-0-passacaille',10.14,14.54),('Bb-11-chaconne',5.5,9.9),
                       ('C-0-passacaille',0.,4.4),('G-9-passacaille',6.2,10.6)]:
        packet=json.loads((L/f'172-{name}.json').read_bytes())
        a,b=[packet['arms'][k]for k in ('withdraw','active')]
        old=json.loads((L/f'167-{name}.json').read_bytes())['arms']['active']
        assert old['sha']==a['sha']!=b['sha'] and a['clock']==b['clock']
        x,y=[render(z,lo,hi)for z in (a,b)]
        peak=max(np.max(abs(x)),np.max(abs(y)))
        body=np.concatenate([x,np.zeros((round(.60*SR),2)),y])*.82/peak
        out=L/f'{name}-earlier-then-R172.wav'
        with wave.open(str(out),'wb')as f:
            f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR)
            f.writeframes(np.round(body*32767).astype('<i2').tobytes())
        delta=np.sqrt(np.mean((x-y)**2,axis=1))
        first=np.flatnonzero(delta>.001*peak)
        assert len(first)>SR*.15 and np.max(abs(body))<.83
        r=dict(earlier=old['sha'],now=b['sha'],start=lo,stop=hi,restart=5.,changedAt=round(first[0]/SR,4),
            relativeDeltaDb=round(float(10*np.log10(np.sum(delta**2)/np.mean(x*x)/len(x))),2),
            wav=sha(out.read_bytes()))
        records[name]=r
        print(name,r['changedAt'],r['relativeDeltaDb'])
    (L/'render.json').write_text(json.dumps(records,indent=1)+'\n')
if __name__=='__main__':main()

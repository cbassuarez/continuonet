"""Descriptive reference windows. No fitting. No note streams saved."""
from pathlib import Path
from hashlib import sha256
import json,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import HERE,LOCAL,source,transients,attacks,match,comb,movements,TRAIN
import numpy as np
def report(c,h,t,pitches,close,threshold,start,stop):
    mask=(c>=start)&(c<stop)&(h>=threshold)
    window=c[mask]
    def hits(delta):
        y=window+delta
        hit=abs(t[match(y,t)]-y)<=.018
        return hit
    hit=hits(0.)
    dt=np.diff(window)
    pairs=hit[:-1]&hit[1:]
    return dict(detections=len(window),harmonic=int(sum(hit)),keys=int(sum(close[mask]&hit)),
         shifted=[int(sum(hits(delta)))for delta in (-.03,.03)],
         detectedQuartiles=np.percentile(dt*1000,[25,50,75]).round(2).tolist(),
         maxGap=round(float(max(dt)*1000),1),
         supported=int(sum(pairs)),supportedMedian=round(float(np.median(dt[pairs])*1000),2),
         motions=len(movements(dict(t=window,p=pitches[mask]))[0]))
def study():
    # Selected after looking at the whole fantasia in 4 s windows.
    x,peaks,meta=source(TRAIN[0])
    c,h=transients(x)
    keys,_=comb(x,c,TRAIN[0])
    a=attacks(peaks,c,h)
    t=a['t']-.00375
    same=keys==a['p'][match(c,t)]
    out={str(start):{str(b):report(c,h,t,keys,same,b,start,start+8)for b in (.45,.55,.65)}
         for start in [12,124]}
    return out
def render():
    root=LOCAL/'round060'
    file=root/'continuonet-wave.wav'
    book=json.loads((HERE.parent/'audio.json').read_bytes())
    assert sha256(file.read_bytes()).hexdigest()==book['files'][file.stem]['sha256']
    data=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-ac','1','-ar','16000','-f','f32le','-'])
    y=np.frombuffer(data,dtype='<f4')
    c,h=transients(y)
    base=root/('takes-player-'+book['checkpoint'][:12])
    take=json.loads((base/'source.json').read_bytes())['takes']['source-r060-wave']['take']
    stop=take['bass'][3]
    ts=np.asarray([a for m,a,b,_ in take['notes'] if a<stop and m>50])
    assert len(ts)==81
    result={}
    for cut in (.45,.55,.65):
        taps=c[(h>=cut)&(c<stop)]
        def count(d):
            y=ts+d
            return int(sum(abs(taps[match(y,taps)]-y)<=.018))
        result[str(cut)]=dict(strikes=len(ts),detected=len(taps),matched=count(0),
             shifted=[count(-.03),count(.03)],medianMs=round(float(np.median(np.diff(taps))*1000),2))
    return result
out=dict(source=TRAIN[0],measured=study(),render=render())
(HERE/'density.json').write_text(json.dumps(out,indent=1)+'\n')
print(out)

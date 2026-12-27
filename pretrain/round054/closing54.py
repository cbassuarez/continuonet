"""Summarize completed upper contacts before a terminal tonic. Times in milliseconds."""
from functools import lru_cache
from statistics import median
from pathlib import Path
from math import exp,fsum,log2
import json

def point(b,d,ms,keys):
    rows=sorted((t,m,u) for t,m,u in keys if m>=max(48,b+3) and 0<=t<ms)
    early=[(t,m,u) for t,m,u in rows if t<=min(240,ms-61)]
    chord=(len(early)>=2 and len({m for t,m,u in early})==len(early)
           and min(u for t,m,u in early)>=early[-1][0]+32)
    wide=chord and early[-1][0]-early[0][0]>=48
    return (int(chord),int(wide),int(len({m for t,m,u in rows})<len(rows)),
            int(any(240<t<ms-61 for t,m,u in rows)),ms/d)

def features(d,past):
    def avg(xs,k):return sum(v[k] for v in xs)/(len(xs)+2)
    recent=past[-4:]
    rate=median(x[-1] for x in past[-6:]) if past else 700
    return [1.,log2(min(4,max(.5,d))/2),log2(max(.25,min(1.8,rate/700)))]+[
        avg(xs,k) for xs in (recent,past[-16:]) for k in range(4)]

@lru_cache(1)
def model():
    return json.loads(Path(__file__).with_name('closing54.json').read_bytes())

def posterior(x):
    m=model()
    if 'weights' not in m:return m['prior']
    p=[exp(fsum(a*b for a,b in zip(w,x[:len(w)],strict=True))) for w in m['weights']]
    return [v/sum(p) for v in p]

def forecast(p):
    if 'weights' not in model():return model()['prior']
    import keyaudit
    tempo=[(round(q*960),r['mpb']) for (m,q,*_),r in zip(p['bass'],p['trajectory'],strict=True)]
    clock=keyaudit.clock(tempo)
    past=[]
    rows=p['fingering']['assignments']
    for j in range(max(0,len(tempo)-17),len(tempo)-1):
        start,end=tempo[j][0],tempo[j+1][0]
        b,_,d,*_=p['bass'][j]
        def ms(t):return (clock(t)-clock(start))/960000
        keys=[(ms(r['tick']),r['pitch'],ms(r['end'])) for r in rows if r['track']==2 and start<=r['tick']<end]
        past.append(point(b,d,ms(end),keys))
    return posterior(features(p['bass'][-1][2],past))

"""Local French audio analysis. All pitch/token streams stay in memory."""
from pathlib import Path
from hashlib import sha256
from statistics import median
from fractions import Fraction
import numpy as np
import json,sys,subprocess
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
WORK=ROOT/'local/work'
OUT=ROOT/'local/round060/french'
V=WORK/'v15'
sys.path.insert(0,str(V))
import sound14 as s
assert sha256((V/'sound14.py').read_bytes()).hexdigest()=='b275391b44f7c3e9d4a2e1d1bd5b684954228b3cd4bbb4dec645468b386fa90b'
CAT={}
for sub,h in (('imslp','24927e1d5f2f80ee47f4f2287311358dd21d93eda1cdbbd765c54b784a8061a2'),('magna','ae2bbfbd1731c0fcc10cdf01f4adddb1c5242b6f22b5fdc910e97f6ce200bf17')):
    raw=(V/f'corpus15/{sub}/index.json').read_bytes()
    assert sha256(raw).hexdigest()==h
    CAT.update(json.loads(raw))
DEV=[f'i15_{n}' for n in range(68080,68084)]+[f'm15_cbooth-louiscouperin_{j:02}'for j in (1,9,15,16,17,22)]
HELD=['i15_553611','i15_553612']+[f'i15_fc{i:02}' for i in range(1,26)]
assert not {CAT[k]['player']for k in DEV}&{CAT[k]['player']for k in HELD}

def load(k):
    booth=k.startswith('m15')
    path,=list((WORK/'sources15' if booth else V/'corpus15/imslp').glob(k+'.*'))
    raw=sha256(path.read_bytes()).hexdigest()
    assert CAT[k]['sha256']==raw and CAT[k]['instrument']=='harpsichord'
    x=s.audio(path)
    if booth:
        x=x[:-s.RATE*35]
        assert abs(len(x)/s.RATE-CAT[k]['seconds_scanned'])<.02
        events,shift=s.taps(x)
    else:
        cache=json.loads((V/f'corpus14/peaks/{k}.json').read_bytes())
        assert cache['sha256']==raw
        events,shift=cache['events'],cache['offset']
    return x,np.asarray(events),np.asarray(shift)

def centers(ev,threshold=.47):
    e=ev[(ev[:,2]>=threshold)&(ev[:,3]>=.03)]
    ts=e[:,0]
    out=[]
    for j,(t,p,w,b) in enumerate(e):
        lo,hi=np.searchsorted(ts,[t-.032,t+.032])
        if lo+e[lo:hi,2].argmax()!=j:continue
        ambiguity=max([0.]+[u for v,q,u,c in e[lo:hi] if q!=p])
        out.append((t,p,w,ambiguity/w))
    return np.asarray(out)

def spans(p):
    result=[]
    beg=0
    for j,d in enumerate(np.diff(p)):
        if d==0 or abs(d)>12 or j and (p[j]-p[j-1])*d<=0:
            if j-beg>=2 and abs(p[j]-p[beg])>=7:result.append((beg,j))
            beg=j+(d==0 or abs(d)>12)
    if len(p)-1-beg>=2 and abs(p[-1]-p[beg])>=7:result.append((beg,len(p)-1))
    return result

def candidates(c):
    ts=c[:,0]
    out=[]
    for n in range(8,31):
        for i in np.where((ts[n-1:]-ts[:len(ts)-n+1])<.18*(n-1))[0]:
            r=c[i:i+n]
            t,p,w,a=r.T
            g=np.diff(t)
            if min(g)<.045 or max(g)>.235 or max(p)-min(p)<12:continue
            d=np.abs(np.diff(p))
            if (d>12).sum()>1 or (d>=3).mean()<.56 or (d==0).sum()>0:continue
            runs=spans(p)
            if len(runs)<2 or sum(b-a for a,b in runs)<.6*(n-1):continue
            if np.mean(w)<.68 or (a>.83).mean()>.25:continue
            out.append((n+np.mean(w),r))
    return [r for _,r in sorted(out,key=lambda x:x[0],reverse=True)]

def unique(series):
    out=[]
    for r in series:
        if not any(r[0,0]<s[-1,0]+.035 and s[0,0]<r[-1,0]+.035 for s in out):
            out.append(r)
    return out

def describe(r):
    t,p,w,a=r.T
    return dict(lo=round(t[0],3),hi=round(t[-1],3),n=len(t),span=int(np.ptp(p)),
                typical_ms=round(median(np.diff(t))*1000),lines=len(spans(p)))
if __name__=='__main__':
    for k in DEV:
        x,e,sft=load(k)
        c=centers(e)
        rows=unique(candidates(c))
        print(k,len(c),len(rows),json.dumps([describe(r) for r in rows[:5]]),flush=True)

"""Exact repetitions and partial turns in a physically realised upper line."""
from pathlib import Path
import numpy as np,sys,json
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round063/sweep'))
from panel import recover,pan,spec

def measures(seq):
    duration=len(seq)
    steps=np.diff(seq)
    assert np.all(steps!=0)
    # Require a complete repeat within each measured window. Candidate
    # period <= half the window. Report also without the first copy.
    def repeat(w):
        return next((d for d in range(2,len(w)//2+1)if w[d:]==w[:-d]),0)
    def windows(size):
        return [repeat(seq[k:k+size]) for k in range(duration-size+1)]
    def longest():
        best=0
        for period in range(2,9):
            cum=0
            for i in range(period,duration):
                cum=cum+1 if seq[i]==seq[i-period]else 0
                if cum>=period:best=max(best,cum+period)
        return best
    turn=[0 if a*b>0 else 1 if a==-b else 2 for a,b in zip(steps,steps[1:])]
    stretch=[max(seq[n:n+6])-min(seq[n:n+6])for n in range(duration-5)]
    w=windows(16)
    fast=windows(12)
    return dict(n=duration,support=len(set(seq)),moves=len(turn),forward=turn.count(0),back=turn.count(1),across=turn.count(2),
        windows=len(w),fixed=sum(bool(x)for x in w),slices=len(fast),stuck=sum(bool(x)for x in fast),
        longest=longest(),period=repeat(seq),span=max(seq)-min(seq),six=float(np.median(stretch)),runs=sum(
          len(set(np.sign(steps[j:j+3])))==1 for j in range(len(steps)-2)))
def cells(row):
    hits={(a,m)for a,b,m,h in pan.keys(row['rows'])if h==2}
    for s,v in zip(row['slots'],row['lines'],strict=True):
        f=v.get('flow54')
        if not f:continue
        assert all((t,m)in hits for t,m in zip(f['times'],f['pitches'],strict=True))
        yield s,f
def describe(motions):
    counts=Counter()
    rows=[]
    for f in motions:
        seq=f['pitches']
        r=measures(seq)
        for k in ('n','moves','across','back','forward','windows','fixed','slices','stuck','runs'):counts[k]+=r[k]
        counts['whole']+=bool(r['period'])
        counts['long']+=r['longest']>=16
        rows.append(r)
    if not rows:return dict(cells=0)
    mid={k:float(np.median([v[k]for v in rows]))for k in ['n','longest','span','six','support']}
    rate=lambda a,b:round(counts[a]/max(1,counts[b]),6)
    return dict(cells=len(rows),medians=mid,counts=counts,repeat16=rate('fixed','windows'),repeat12=rate('stuck','slices'),
              brush=rate('across','moves'),back=rate('back','moves'),forward=rate('forward','moves'),runPerStroke=rate('runs','n'))
def summaries(data):
    out=defaultdict(list)
    for row in data:
        if 'roll'not in row['trace']:continue
        parts=list(cells(row))
        for j,(s,f)in enumerate(parts):
            out[f['mode']].append(f)
            if f['mode']=='wave':
                out['wide'if f['expanded']else'compact'].append(f)
                out['last'if j+1==len(parts)else'earlier'].append(f)
    return {k:describe(v)for k,v in out.items()}
if __name__=='__main__':
    panels={k:summaries(recover('063',k))for k in ('ordinary','fresh','long')}
    res=dict(archive=spec('063')['after_sha256'],panels=panels)
    (D/'baseline.json').write_text(json.dumps(res,indent=1)+'\n')
    for k,v in panels.items():print(k,v['wave'])

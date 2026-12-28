"""Carry a gathered chord through the ensuing upper group forecasts."""
import numpy as np
from r062 import law62

def forecasts(seed,event,f,j):
    # A gathered block replaces three of the nine pending contacts.
    # The next attack outside the gesture keeps its original draw.
    draws=np.random.default_rng([seed,event,62236]).random(len(f['times'])+2)
    heard=[[m]for m in f['pitches'][j-4:j+12]]
    start=j-4
    for t,m in f['extra62']:
        k=f['times'].index(t)-start
        if 0<=k<len(heard):heard[k].append(m)
    rows=[]
    # Groups 4..6 finish the reversing stroke itself. The next five
    # all retain the full chord in their eight-group history.
    for i in range(j+7,j+12):
        prior=heard[i-start-8:i-start]
        bits=''.join(str(int(len(v)>1))for v in prior)
        moved=int(max(prior[-1])!=max(prior[-2]))
        prob=law62.forecast(bits,moved)
        draw=float(draws[i+2])
        if draw<prob:return None
        rows.append([f['times'][i],bits,moved,prob,draw])
    return rows

def scatter(prior,j,n):
    # Give the live hand only the release decisions that still refer to its
    # actual strokes. Preserve the original forecasts for the inverse proof.
    carried=[]
    for r in prior:
        i=r['index']
        if i<j:carried.append(r)
        elif i>=j+n+2:carried.append(dict(r,index=i-(n==9)*2))
        elif 'edits'in r:raise ValueError('lost an earlier spread')
    return carried

def rehearsal(piece,clock):
    keep=dict(bassClock=clock,confirmed165=True)
    for i,v in enumerate(piece['voicelines']):
        f=v.get('flow54',{})
        if f.get('brush69'):keep['sweep']=(i,f['brush69']['index'])
    return keep

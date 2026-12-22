"""Constrained MR03 diagnostic. The previous choice supplies times, not auxiliary labels."""
from itertools import product
import json
import os
import sys
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import numpy as np
from schulenberg import (Q,ROOT,OUT as MR02,falling,EX45,save,notes,assess10,
                         figures,validate,rendered,store,r,record,digest)
import neighbors,poly10
from neighbors_fit import OUT,SEED

DEST=OUT/'45'
HIST=MR02/'45'


def top_at(p,t):
    return max((m for a,b,m,h in notes(p) if h==2 and a<=t<b),default=None)


def choices(m,p,marks):
    score=figures.read(' | '.join([EX45]*2),'Bb',4)
    index={s.t:i for i,s in enumerate(score['slots'])}
    outcome=[]
    alt=deepcopy(p)
    # Remove just the internal auxiliary pitches. Anchors, entry and stop are fixed.
    for mark in marks:
        t=mark['slot']
        idx=index[t]
        s=score['slots'][idx]
        ticks=mark['new']
        host=top_at(alt,t*Q)
        assert ticks[0]==t*Q and all(top_at(alt,a)==host for a in ticks[::2])
        moving=[next(n for n in alt['actions'] if n['hand']=='R' and round(n['on']*Q)==tick)
                for tick in ticks[1::2]]
        assert len(ticks)==2*len(moving)+1
        previous=top_at(alt,round((t-.25)*Q))
        goal=top_at(p,round((t+s.d)*Q))
        if goal is not None and abs(goal-host)>7:goal=None   # register break on repeat
        scale=poly10.scale(s,host,1)
        prior=score['slots'][idx-1]
        # Keep a chromatic inflection from an explicit immediately preceding
        # diminished fifth if that is the semitone that just resolved.
        if previous is not None and abs(previous-host)==1 and previous%12 in prior.must:
            scale[previous-host]=previous
        u=neighbors.upper(m,host,s.b,previous,goal)
        rng=np.random.default_rng([SEED,t,2])
        draw,turn=rng.random(2)
        offers=[]
        for way,change in product([1,-1],[False,True]):
            if change and len(ticks)<7:continue
            signs=[way]*len(moving)
            if change:signs[-1]*=-1
            if any(k not in scale for k in signs):continue
            keys=[scale[k] for k in signs]
            # Test collisions separately from scoring. Do not choose by the old pitches.
            possible=True
            for n,k in zip(moving,keys):
                held=[x for x in alt['actions'] if x is not n and
                      x['on']<n['end'] and n['on']<x['end']]
                if any(x['m']>=k or (x['hand']=='R' and k-x['m']>12) for x in held):
                    possible=False
            if possible:offers.append((way,change,keys))
        if not offers:
            outcome.append(dict(t=t,held=True))
            continue
        side=1 if draw<u else -1
        ending=turn<m['terminal_switch']
        side,ending,keys=min(offers,key=lambda row:(row[0]!=side,row[1]!=ending))
        original=[n['m'] for n in moving]
        for n,k in zip(moving,keys):n['m']=k
        outcome.append(dict(t=t,before=previous,goal=goal,anchor=host,upper=u,offers=len(offers),
                            side=side,terminal_change=ending,original=original,chosen=keys,
                            start=round(.13+record.clock(p)[1](t),4),
                            moved=sum(a!=b for a,b in zip(original,keys))))
    for event,action in zip(alt['events'],alt['actions']):
        event[0]=action['m']
    return alt,outcome


def main():
    assert not (DEST/'review').exists()
    model=json.loads((OUT/'neighbors.json').read_bytes())
    assert (OUT/'player/neighbors.json').read_bytes()==(OUT/'neighbors.json').read_bytes()
    assert digest(OUT/'neighbors.json')==json.loads((OUT/'scores.json').read_text())['sha256']['local/rhythm/micro-03/neighbors.json']
    (_,original),marks=falling()
    old=json.loads((HIST/'evidence.json').read_text())
    assert assess10.encode(original)==(HIST/'study/piece.mid').read_bytes()
    next_piece,changes=choices(model,original,marks)
    print([(x['t'],x['original'],x['chosen'],x['moved']) for x in changes],flush=True)
    # Negative test: invent different old auxiliary choices without changing any
    # held key. The chosen pitches must be independent of those old choices.
    other=deepcopy(original)
    slots={t for mark in marks for t in mark['new'][1::2]}
    for n in other['actions']:
        if round(n['on']*Q) in slots and n['hand']=='R':n['m']=76
    check,_=choices(model,other,marks)
    assert notes(check)==notes(next_piece)
    assert sum(a['moved']>0 for a in changes)>=2
    assert record.clock(original)[0]==record.clock(next_piece)[0]
    assert [(a,b,h) for a,b,m,h in notes(original)]==[(a,b,h) for a,b,m,h in notes(next_piece)]
    assert [(a,b,m,h) for a,b,m,h in notes(original) if a not in slots or h!=2]==[
            (a,b,m,h) for a,b,m,h in notes(next_piece) if a not in slots or h!=2]
    log=dict(changes=changes,untouched_times=True,old_pitch_negative_control=True)
    levels=[]
    for name,p in zip(('reference','alternative'),[original,next_piece]):
        dest=DEST/name
        dest.mkdir(parents=True,exist_ok=True)
        data=assess10.encode(p)
        (dest/'piece.mid').write_bytes(data)
        log[name]=validate('45',p,data,dest)
        x=rendered(p,data)*old['audio']['gain']
        assert len(x)==old['audio']['frames']
        info=store(dest/'piece',x)
        levels.append(info['integrated_lufs_and_peak_dbtp'])
        if name=='reference':
            assert (dest/'piece.wav').read_bytes()==(HIST/'review/listen/A.wav').read_bytes()
    assert abs(levels[0][0]-levels[1][0])<=.3 and max(l[1] for l in levels)<-2
    log['levels']=levels
    print(levels,flush=True)
    save(DEST/'evidence.json',log)


if __name__=='__main__':main()

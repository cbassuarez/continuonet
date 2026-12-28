"""R115 practice policy for two rhythms of the same already proposed line."""
from contextlib import contextmanager
from functools import lru_cache
import json
from math import log
from pathlib import Path
from unittest.mock import patch

from r083 import intent83
from r110 import divide110
import reader
from cell_timing import WIDTHS,context,key,label


@lru_cache(None)
def model():
    return json.loads(Path(__file__).with_name('cell_timing.json').read_text())


def notation(p,c):
    # Insist on the actual nominal spacing offered by the hand planner.
    # Its template can have been shortened to keep dissonances playable.
    if c['skip'] or c['previously'] or c.get('twice') or c.get('revive'):
        return None
    t=tuple(c['attack'])+(() if c['bind'] else (p.b,))
    ticks=tuple(b-a for a,b in zip(t,t[1:]))
    if t[0]!=p.a or t[-1]!=p.b or min(ticks)<=0:
        return None
    r=label(ticks)
    return r if r!='other' else None


def alternative(p,i,idx,cands):
    current=cands[idx]
    count=len(current['keys'])-int(current['bind'])
    draw=getattr(p,'pending110',None)
    s=p.env.sl[i]
    width=p.b-p.a
    if (count not in (2,3,4) or width not in WIDTHS or draw is None or len(draw)!=len(cands)
            or int(draw.argmax())!=idx or not p.depth or i in p.hide_rhythm or i in p.meter_mask
            or i in p.kb.cad.starts or i in p.kb.cad.land or p.env.carry[i] or s.part
            or p.env.score[s.event]['multi'] or getattr(s,'sixth19',None) or getattr(s,'hemi',0)
            or p.log[-1].get('prior') or intent83.prior(i) or s.beat+s.d>p.env.meter+1e-7):
        return None
    original=notation(p,current)
    if not original:return None
    sig=p.env.tag.get('time_signature')
    if not sig:return None
    ctx=context('/'.join(map(str,sig)),round(s.beat*960),width,current['keys'][:count])
    table=model()
    phase=table.get(key(ctx[:4]))
    if not phase:return None
    meter=table[key(ctx[:3])]
    def relative(timing):
        return log(phase['p'][timing]/meter['p'][timing])
    best,change=0.,None
    for j,c in enumerate(cands):
        if (j==idx or c['keys']!=current['keys'] or not divide110.preserve(current,c)
                or c['a']!=current['a'] or draw[j]<=draw[idx]-1.2):
            continue
        timing=notation(p,c)
        if not timing or timing==original or not phase['counts'].get(timing):continue
        # Credit only the phase-specific gain over the marginal meter.
        # The reader's existing sampled ranking and attack budget stay in force.
        gain=relative(timing)-relative(original)
        margin=min(1.2,.85*gain)+float(draw[j]-draw[idx])
        if margin>best:
            best=margin
            change=(j,dict(cell=key(ctx[:4]),was=original,now=timing,
                benefit=round(gain,5),margin=round(margin,5),rank=current['rank']))
    return change


@contextmanager
def active():
    # Let the native listener have first refusal, including its fallback.
    # Physical checks and eventual recording of heard notes stay in the reader.
    with reader._LOCK:
        base=divide110.choice
        def select(p,i,idx,cands,proposed):
            pick=base(p,i,idx,cands,proposed)
            if pick!=idx:return pick
            alt=alternative(p,i,idx,cands)
            if not alt:return idx
            j,audit=alt
            row=p.log[-1]
            # R110 records withdrawals in this row when perform_choice fails.
            entry=row.setdefault('meter110',{})
            entry['practice']=audit
            return j
        with patch.object(divide110,'choice',select):
            yield

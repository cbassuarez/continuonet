"""Opening pedal policy inside the local R106 reader, before the hand commits."""
from contextlib import contextmanager
from fractions import Fraction
from itertools import takewhile
from unittest.mock import patch

import decisions
import figures
import keybed
import reader


def opening(c):
    if (c.get('style')!='air' or c.get('form') or c.get('bpm',78)>90
            or c.get('silent') or c.get('hands') or c.get('section')):
        return ()
    meter=str(c.get('meter',4))
    width=4*float(Fraction(meter)) if '/' in meter else float(meter)
    score=figures.read(c['text'],c['key'],width)
    slots=score['slots']
    head=tuple(takewhile(lambda s:s.b==slots[0].b,slots))
    if len({s.event for s in head})<3 or sum(s.d for s in head)<8:
        return ()
    return head


@contextmanager
def support(c):
    head=opening(c)
    if not head:
        yield set()
        return
    def choices(s,home,octaves,i,excluded=None):
        options=vocabulary(s,home,octaves,i,excluded)
        if i>=len(head) or s.b!=head[i].b or s.event in octaves:
            return options
        # Stay in an accompanying register. Never discard the last feasible
        # realization of an obligation, and keep the learned choice among grips.
        low=tuple(v for v in options if v[-1]<=min(71,s.b+19))
        return tuple(v for v in low if v[0]>=s.b+5) or low or options

    def boundary(kb,i,end):
        if c.get('instrument')!='harpsichord' or i+1>=len(head):
            return set()
        env=kb.right.env
        if (env.organ or i+1>=len(env.sl) or env.sl[i].event>=env.n or
            env.sl[i].event==env.sl[i+1].event or
            env.sl[i].b!=env.sl[i+1].b or env.sl[i].b!=head[i].b):
            return set()
        common=set(env.path[i])&set(env.path[i+1])
        # A written resolution can require a finger through this boundary.
        for j in (i,i+1):
            common.difference_update(env.enter[j],env.leave[j],env.carry[j])
        if not common or kb.sec(end-kb.start)<1.45:
            return set()
        # When every voice is the same, leave a finger free to speak on
        # the next attack. Alternate inner voices as the pedal continues.
        if len(common)==len(env.path[i+1]):
            return {sorted(common)[(kb.k+1)%len(common)]}
        return set()

    def prepare(kb,events,i,end):
        free=boundary(kb,i,end)
        if free:
            gap=kb.ticks(.088)
            events=[(a,end-gap if h=='R' and kind in ('place','spread') and m in free
                     and b==end and end-a>gap+kb.ticks(.2) else b,m,h,kind,must)
                    for a,b,m,h,kind,must in events]
        return commit(kb,events,i,end)

    def lengthen(kb,m,t,u):
        if u==kb.stop and kb.k<head[-1].event:
            i=kb.right.env.parts[kb.k][-1]
            if m in boundary(kb,i,u) and u-t>kb.ticks(.29):
                u-=kb.ticks(.088)
        return extend(kb,m,t,u)

    # Limit the changes to this one reading. The reader still checks the
    # score, all key events, transfers, MIDI and any continuation itself.
    with reader._LOCK:
        vocabulary=decisions.vocabulary
        commit=keybed.Bed.commit
        extend=keybed.Bed.extend
        with patch.object(decisions,'vocabulary',choices), patch.object(keybed.Bed,'commit',prepare), \
                patch.object(keybed.Bed,'extend',lengthen):
            # When the written changes already carry a moving part, preserve
            # that part instead of adding a second stream of free divisions.
            yield set(range(len(head))) if sum(s.part>0 for s in head)>=2 else set()

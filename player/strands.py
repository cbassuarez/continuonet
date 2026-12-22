"""Empirical sampler of connected, single-line score excerpts.

Refit with python3 -B strands.py [studies/variation]. Candidate contours
retain source timing and pitches. Adaptation to the chosen bass/key is
the caller's job. Only NumPy and models/strands.json needed at inference.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
MODEL = HERE/'models/strands.json'
REPORT = HERE/'results/strands.json'
TPQ = 96
RATES = (1.05, 2.14, 3.62)


def _trace(events, sustained=False):
    """Highest-scoring monophonic path through possibly polyphonic attacks.

    Keep the complete duration, prefer longer connected phrases, discourage
    leaps and repeated pitches. No overriding a sounding note to follow
    a higher finger. An extracted path need not be a single engraved voice.
    """
    paths = []
    for a,b,p in sorted(set(events)):
        duration = (b-a)/TPQ
        gain = (.20 + min(3., duration)**1.65 if sustained
                else .72 + min(2., duration))
        best, prev = gain, -1
        for j,(u,v,q,s,_) in enumerate(paths):
            if v > a:
                continue
            interval = abs(p-q)
            cost = .048*interval + .12*max(0,interval-5)
            if interval == 0:
                cost += .82
            value = s + gain - cost + ((.10 if sustained else .45) if v == a else 0.)
            if value > best:
                best, prev = value, j
        paths.append((a,b,p,best,prev))
    if not paths:
        return []
    idx = max(range(len(paths)),key=lambda i:paths[i][3])
    notes = []
    while idx >= 0:
        a,b,p,_,idx = paths[idx]
        notes.append([a,b,p])
    return _join(reversed(notes))


def _join(events):
    out = []
    for a,b,p in events:
        if out and p == out[-1][2] and a == out[-1][1]:
            out[-1][1] = b
        elif not out or p != out[-1][2] or a-out[-1][1] >= TPQ/2:
            out.append([a,b,p])
    return out


def _learn(src):
    # Re-run source checks, including score/MIDI agreement for Bach.
    sections = src.build()
    bach = src.bach()
    couperin = src.dcml('couperin','c03n08_chaconne_legere')
    rows = []
    for work in sections:
        key = work['id']
        for i,c in enumerate(work['cycles']):
            if key == 'hwv430d':
                name = 'Aria' if i == 0 else f'Var{i}'
                events = src.dcml('handel', 'hwv430d_Grobschmied_'+name)
            else:
                events = {'bwv582':bach,'couperin3':couperin}[key]
            start = round(c['start_q']*TPQ)
            length = round(c['quarters']*TPQ)
            bar = round({'bwv582':3, 'hwv430d':4, 'couperin3':1.5}[key]*TPQ)
            def ticks(q):
                return round(q*TPQ)-start
            # Also capture running lines carried by the lower manual or
            # staff when the upper hand stands still. Never use the pedal.
            for staff in (0,1):
                notes = [(max(0,ticks(a)),min(length,ticks(b)),p)
                         for a,b,p,r in events
                         if staff==r and ticks(a)<length and ticks(b)>0]
                line = _trace(notes)
                if len(line)<4 or (staff and len(line)*TPQ/length < 1.85):
                    continue
                assert all(any(u==a and p==q for u,v,q in notes) for a,b,p in line)
                rows.append(dict(work=key, section=i, staff=staff+1, bar=bar,
                                 ticks=length, notes=line))
                # Look for a different sustained strand where several
                # voices share the upper staff. Avoid manufacturing
                # a sparse line by simply dropping intervening notes.
                if not staff:
                    other = _trace(notes, sustained=True)
                    if (4 <= len(other) <= min(.8*len(line),1.85*length/TPQ)
                            and sum(b-a for a,b,p in other) >= .8*length
                            and all(b-u<=1.5*TPQ for (_,u,_),(b,_,_) in zip(other,other[1:]))):
                        rows.append(dict(work=key, section=i, staff=1, bar=bar,
                                         ticks=length, notes=other))
    return rows


@lru_cache(maxsize=1)
def _model():
    return json.loads(MODEL.read_text())['traces']


def _cut(row, start, length):
    # Continue the same idea if the requested pass exceeds a section.
    # Preserve rests at each end, including any pickup before a downbeat.
    events = []
    for base in range(-start,length,row['ticks']):
        for a,b,p in row['notes']:
            if base+a >= length:
                break
            if base+b > 0:
                events.append((max(0,base+a),min(length,base+b),p))
    return _join(events)


@lru_cache(maxsize=48)
def _options(index, ticks):
    target = RATES[index]
    groups = {}
    for i,row in enumerate(_model()):
        limit = max(0,row['ticks']-ticks)
        # Whole-bar offsets retain the source section's pickup phase.
        choices = []
        for start in range(0,limit+1,row['bar']):
            events = _cut(row,start,ticks)
            if not events:
                continue
            rate = len(events)*TPQ/ticks
            spread = (.235,.185,.17)[index]
            weight = math.exp(-.5*(math.log(rate/target)/spread)**2)
            # Downweight large jumps and fragments consisting mainly of
            # silence, without regularizing the actual inter-onset times.
            jumps = sum(abs(b[2]-a[2])>8 for a,b in zip(events,events[1:]))
            fraction = sum(b-a for a,b,p in events)/ticks
            weight *= math.exp(-5*jumps/len(events)) * min(1.,fraction/.65)
            weight *= .6 if row['staff']==2 else 1.
            weight *= min(1.,row['ticks']/ticks)**2
            if events[0][0]>TPQ:
                weight *= .25
            if weight>0:
                choices.append((i,start,weight))
        if choices:
            groups[i] = choices
    # Long sections have more possible cuts. Give each a comparable vote.
    candidates, weights = [], []
    for choices in groups.values():
        for i,start,w in choices:
            candidates.append((i,start))
            weights.append(w/len(choices))
    if not candidates:
        raise ValueError('No usable source sections for this duration')
    cdf = np.cumsum(weights)
    return candidates, cdf / cdf[-1]


def line(index, quarters, rng):
    """Sample a contiguous sparse (0), medium (1) or florid (2) line.

    Return chronological (on_q, off_q, pitch) tuples local to a pass.
    """
    if index not in (0,1,2) or not math.isfinite(quarters) or quarters<=0:
        raise ValueError('Expected density 0..2 and positive quarters')
    ticks = max(1,math.ceil(quarters*TPQ))
    candidates,cdf = _options(index,ticks)
    i,start = candidates[int(cdf.searchsorted(rng.random()))]
    return [(a/TPQ,min(quarters,b/TPQ),p) for a,b,p in _cut(_model()[i],start,ticks)]


def _validate():
    rng = np.random.default_rng(714)
    stats = {}
    for q in (6,12,24,48):
        by_rate = []
        for index in range(3):
            rates, signatures = [], set()
            rests = pickup = repeated = n = 0
            for _ in range(256):
                notes = line(index,q,rng)
                assert notes and all(0<=a<b<=q and 0<=p<=127 for a,b,p in notes)
                assert all(u<=b for (a,u,p),(b,v,r) in zip(notes,notes[1:]))
                signatures.add(tuple(notes))
                rates.append(len(notes)/q)
                pickup += notes[0][0]>0
                for (a,u,p),(b,v,r) in zip(notes,notes[1:]):
                    rests += u<b
                    repeated += p==r
                    n += 1
            by_rate.append(dict(rate_p10_p50_p90=np.round(np.quantile(rates,[.1,.5,.9]),3).tolist(),
                                distinct=len(signatures), delayed_entries=pickup, rests=rests,
                                adjacent_repeat_fraction=round(repeated/max(1,n),5)))
        assert all(a['rate_p10_p50_p90'][1]<b['rate_p10_p50_p90'][1]
                   for a,b in zip(by_rate,by_rate[1:]))
        stats[str(q)] = by_rate
    return stats


def train(folder):
    spec = importlib.util.spec_from_file_location('variation_sources',folder/'measure.py')
    src = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)
    traces = _learn(src)
    metadata = dict(format=1, ticks_per_quarter=TPQ, targets=RATES,
        scope='Small empirical library of written score paths, not observed continuo improvisations or independent human takes.',
        changes='Ties joined, grace notes omitted, manual/staff path chosen by dynamic programming, adjacent unisons sustained, 96 ticks per quarter. Cuts may start on held pitches and loop a short section.',
        credits='Mutopia 741 BWV 582, Urs Metzger (public domain). DCML datasets by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. Handel HWV 430d, von Bülow edition, doi:10.5281/zenodo.14996996. Couperin Concert royal III Chaconne légère, Gouin and Tom Schreyer, doi:10.5281/zenodo.15027239.',
        terms='CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/ for derived model and measurements.',
        sources=src.record['urls'], sha256={k:hashlib.sha256((folder/k).read_bytes()).hexdigest()
                                        for k in ('scores.zip','measure.py')})
    MODEL.write_text(json.dumps(dict(**metadata,traces=traces),ensure_ascii=False,separators=(',',':'))+'\n')
    _model.cache_clear()
    _options.cache_clear()
    report = dict(**metadata, paths=Counter(t['work'] for t in traces),
                  notes=sum(len(t['notes']) for t in traces),
                  validation='Seed 714, 256 draws per duration and level in sparse, medium, florid order. Overlapping excerpts are dependent. Checked bounds, monophony and increasing medians.',
                  samples=_validate())
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(report['paths'],report['notes'])
    print(report['samples']['12'])


if __name__=='__main__':
    train(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'studies/variation')

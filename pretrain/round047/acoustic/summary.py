"""Pair and bass-shape summaries. Signal differences, no inferred taste threshold."""
import json,wave
from statistics import median
from hashlib import sha256
from pathlib import Path
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round047'
def load(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
data=load(D/'signals.json')
assert data['script']==digest(D/'render.mjs') and data['plan']==digest(D/'PLAN.md')
assert data['checkpoint']==load(D.parents[1]/'round046/routes.json')['info']['checkpoint']
assert all(digest(L/'contact'/(k+'.json'))==v for k,v in data['inputs'].items())
song=L/'acoustic/continuonet-bass.wav'
assert data['audio']['sha256']==digest(song)
with wave.open(str(song)) as w:
    assert w.getnchannels()==2 and w.getframerate()==44100 and w.getnframes()/44100==data['audio']['seconds']
rows=data['rows']
assert len({r['id'] for r in rows})==len(rows)
assert all(r['neighbor']['peak']>.001 and r['attack']['repeat']< -80 and
           r['lead']['vsMix']< -80 and r['attack']['vsMix']>r['attack']['repeat']+20 for r in rows)
def bounds(xs):
    xs=list(xs)
    if xs:return [min(xs),median(xs),max(xs)]
def describe(xs):
    shapes={tuple(r['shape']) for r in xs}
    medians=[median(r['attack']['vsNext'] for r in xs if tuple(r['shape'])==s) for s in shapes]
    return dict(n=len(xs),shapes=len(shapes),readings=len({(r['panel'],r['index']) for r in xs}),
        positions=len({(tuple(r['shape']),r['event']%len(r['shape'])) for r in xs}),
        relative_by_shape=bounds(medians),
        relative=bounds(r['attack']['vsNext'] for r in xs),
        times_at_or_above_next=[r['id'] for r in xs if r['attack']['vsNext']>=0],
        interaction=bounds(r['attack']['interaction'] for r in xs),
        incoming=bounds(r['attack']['nextInMix'] for r in xs),
        sustain_ms=bounds(r['returnMs'] for r in xs),
        late=bounds(r['late']['vsNext'] for r in xs if r['late']),
        counts={k:sum(r[k] is not None for r in xs) for k in ('late','followingEvent')},
        lead_peak=max(r['lead']['peak'] for r in xs),above_initial_peak_check=[r['id'] for r in xs
             if max(r['lead']['peak'],r['first20']['peak'])>=.00001],
        repeat_db=max(r['attack']['repeat'] for r in xs),
        compared_to_mix={k:bounds(r[k]['vsMix'] for r in xs if r[k]) for k in
                         ('lead','first20','neighbor','home','attack','late','followingEvent')})
parts={k:[r for r in rows if r['group']==k or r['role']==k] for k in ('pairs','planned','earlier','other')}
assert [len(parts[k]) for k in ('pairs','planned')]==[12,54]
extremes=sorted(parts['pairs'],key=lambda r:r['attack']['vsNext'])
assert [r['id'] for r in data['windows']]==[extremes[0]['id'],extremes[-1]['id']]
report=dict(signals=digest(D/'signals.json'),all=describe(rows),**{k:describe(xs) for k,xs in parts.items()})
(D/'summary.json').write_text(json.dumps(report,indent=1)+'\n')
print(report['all'])

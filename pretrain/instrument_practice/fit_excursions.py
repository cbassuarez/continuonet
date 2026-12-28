"""Offline viol course choice. Writes only local/instrument_practice/excursions.json."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import log2
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'local/instrument_practice'
OUTPUT = LOCAL/'excursions.json'
AUDIT = LOCAL/'positions-revised.json'
sys.path.insert(0, str(HERE))
from hands import (SCALE_MM, TUNINGS, _cents, frame, fret_mm, hand_release,
                   pitches, positions, utility)
from viol_gesture import play

V = 'viol'
SEED = 42017
EARLIER = json.loads((HERE/'hands.json').read_bytes())[V]['weights']
BASE = ('bias', 'fret_delta', 'open_lost', 'cents')
SIDE = ('crossing_saved', 'move_delta', 'shift_delta', 'retained_delta')
FEATURES = BASE + tuple(edge+'_'+f for edge in ('in','out') for f in SIDE)
NAMES = ('both', 'incoming', 'outgoing', 'shuffled')
STEPS = 24
L2 = .4


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tone(s):
    return pitches(V,s)[0]


@lru_cache(None)
def choices(m):
    return tuple(sorted(((pos,) for pos in positions(V,m)),key=lambda s:s[0][1]))


@lru_cache(None)
def cents(s):
    (course,fret), = s
    return _cents(TUNINGS[V][course-1])-1200*log2(1-fret_mm(V,fret)/SCALE_MM[V])


def neck(s,held):
    # An open string keeps the established hand location.
    return fret_mm(V,frame(s)) if s[0][1] else held


@lru_cache(None)
def edge(a,b,held):
    return (abs(a[0][0]-b[0][0]),hand_release(V,a,b)/.04,
            abs(neck(b,held)-held)/40,int(a==b))


def describe(a,low,high,b):
    initial = neck(a,fret_mm(V,1))
    bend = abs(cents(low)-cents(high))
    out = [1., (high[0][1]-low[0][1])/5, int(low[0][1]==0), bend/10]
    for l,h in [(edge(a,low,initial),edge(a,high,initial)),
                (edge(low,b,neck(low,initial)),edge(high,b,neck(high,initial)))]:
        out.extend([l[0]-h[0],h[1]-l[1],h[2]-l[2],h[3]-l[3]])
    return out


def allowed(x):
    # Equal target frequency, strict net crossing benefit and no added
    # displacement or transfer time on either side of the candidate.
    return x[3]<.0001 and x[4]+x[8]>0 and max(x[5],x[6],x[9],x[10])<=1.e-9


@lru_cache(None)
def initial(a,span,connected):
    _,_,state = play(a,0.,span,connected=connected,strong=True)
    if not state['neck']:
        state = dict(state,neck=fret_mm(V,1)/1000)
    return state


@lru_cache(None)
def middle(a,s,span,connected):
    notes,info,state = play(s,span,span,initial(a,span,connected),connected=connected)
    assert all(n[0]==tone(s) and (n[3]>>1)&7==s[0][0] for n in notes)
    return info['delay_s'],state


def timing(a,s,b,span,connected):
    wait,state = middle(a,s,span,connected)
    notes,info,_ = play(b,span*2,span,state,connected=connected)
    assert all(n[0]==tone(b) and (n[3]>>1)&7==b[0][0] for n in notes)
    return wait,info['delay_s']


def slower(wait1,wait2):
    return any(y>x+1.e-8 for x,y in zip(wait1,wait2,strict=True))


def tasks():
    # Do not give the fitter the realized scheduler state or future delay.
    shapes = [s for m in range(38,70) for s in choices(m)]
    for m in range(38,70):
        pair = choices(m)
        if len(pair)!=2:
            continue
        l,h = pair
        assert tone(l)==tone(h)==m
        outside = [s for s in shapes if abs(tone(s)-m)<=7]
        for a,b in product(outside,repeat=2):
            x = describe(a,l,h,b)
            # Two tempi, two bowings. Require a stable answer across all four,
            # one row per proposal. No fitting on the native readings.
            delays = [slower(timing(a,l,b,dt,legato),timing(a,h,b,dt,legato))
                      for dt,legato in product((.18,.54),(False,True))]
            yield dict(center=m, x=x, guard=allowed(x), late=any(delays),
                       shape=(a,l,h,b),
                       first=all(s[0][1]<=4 for s in (a,b,h)),
                       earlier=utility(EARLIER,a,h,.54)>utility(EARLIER,a,l,.54),
                       stay=a[0][0]==b[0][0]==h[0][0])


def train(X,y,cols):
    x = X[:,cols]
    w = np.zeros(x.shape[1])
    for _ in range(STEPS):
        p = 1/(1+np.exp(np.clip(-x@w,-40,40)))
        curvature = (x.T*(p*(1-p)))@x + L2*np.eye(len(w))
        w += np.linalg.solve(curvature,x.T@(y-p)-L2*w)
    full = np.zeros(X.shape[1])
    full[cols] = w
    return full.tolist()


def fit(X,y,pc):
    rng = np.random.default_rng(SEED)
    weights = {}
    for k in sorted(set(pc.tolist())):
        t = pc!=k
        assert set(pc[t]).isdisjoint(set(pc[~t])) and 0<y[t].sum()<t.sum()
        assert np.ptp(X[t,1:],axis=0).min()>0
        weights[str(k)] = {name:train(X[t],rng.permutation(y[t]) if name=='shuffled'
                                      else y[t],cols)
                           for name,cols in zip(NAMES,[slice(None),slice(8),
                                              [0,1,2,3,8,9,10,11],slice(None)],strict=True)}
    return weights


def metrics(y,p):
    return dict(n=len(y),target=int(y.sum()),switched=int(p.sum()),
                missed=int((y&~p).sum()),unwanted=int((p&~y).sum()),
                errors=int((p!=y).sum()))


def evaluate(rows,X,y,pc,weights):
    field = lambda key:np.array([r[key] for r in rows],dtype=bool)
    guard,late = field('guard'),field('late')
    decisions = dict(low=np.zeros_like(y),earlier=field('earlier'),stay=field('stay'),physical=guard)
    for name in NAMES:
        raw = np.array([np.dot(x,weights[str(k)][name])>0 for x,k in zip(X,pc,strict=True)])
        decisions[name] = raw
        decisions[name+'_guarded'] = raw&guard
    # Deliberately identical candidate representations must leave every
    # proposal alone, including on rows with a strong real switching signal.
    identical = [describe(a,l,l,b) for a,l,h,b in (r['shape'] for r in rows)]
    assert not any(map(allowed,identical))
    no_change = sum(int(np.dot(x,weights[str(k)]['both'])>0)
                    for x,k in zip(identical,pc,strict=True))
    equal = X[:,4]+X[:,8]==0
    first = field('first')
    earlier_held = np.isin(pc,[2,7,10])
    def example(mask):
        if not mask.any():
            return None
        i = np.flatnonzero(mask)[0]
        return dict(center=rows[i]['center'],positions=rows[i]['shape'],features=rows[i]['x'])
    return dict(identical=dict(n=len(identical),raw=no_change),
                missed_first=example(first&y&~decisions['both']),
                changed_equal=example(equal&decisions['both']),
                late_guarded=example(late&decisions['both_guarded']),
                all={name:dict(metrics(y,p),
                    extra_delay=int((p&late).sum()),outside_guard=int((p&~guard).sum()))
                    for name,p in decisions.items()},
                earlier_held={name:metrics(y[earlier_held],p[earlier_held])
                              for name,p in decisions.items()},
                unchanged_crossing={name:metrics(y[equal],p[equal]) for name,p in decisions.items()},
                first_position={name:metrics(y[first],p[first]) for name,p in decisions.items()},
                by_center_class={str(k):{name:metrics(y[pc==k],p[pc==k])
                                 for name,p in decisions.items()} for k in sorted(set(pc.tolist()))})


def native(weights):
    audit = json.loads(AUDIT.read_bytes())
    assert audit['seed']==71102 and audit['positions']['single']['fitted_disagrees']==0
    out = []
    for g in audit['examples']:
        a,l,h,b = [tuple(map(tuple,g[key])) for key in ('previous','position','alternative','following')]
        assert tone(l)==tone(h)==g['keys'][0] and (l,h)==choices(tone(l))
        assert abs(g['prior_mm']-neck(a,fret_mm(V,1)))<.01
        x = describe(a,l,h,b)
        assert abs(x[3]*10-g['cents'])<.001 and x[4]+x[8]==g['crossing_saved']
        assert abs((x[5]+x[9])*40-g['extra_hand_ms'])<.01
        key = str(tone(l)%12)
        raw = {n:bool(np.dot(x,w)>0) for n,w in weights[key].items()}
        delay = g['delay_ms']
        late = slower(delay['baseline'],delay['alternative'])
        out.append(dict(piece=g['name'],event=g['event'],frets=g['frets'],
                        center=tone(l),raw=raw,guard=allowed(x),later=late,
                        selected=raw['both'] and allowed(x),exact_layers=all(
                            g[k]['exact'] for k in ('selected','other_coverage'))))
    # The unchanged-distance control uses all paired single-note windows
    # with fixed outside single grips within each piece.
    rows = audit['grips']
    negative = Counter()
    for prev,g,nxt in zip(rows,rows[1:],rows[2:]):
        if prev['name']!=g['name'] or g['name']!=nxt['name'] or g.get('crossing_saved')!=0:
            continue
        a,l,b = [tuple(map(tuple,row['position'])) for row in (prev,g,nxt)]
        if max(len(a),len(l),len(b))!=1:
            continue
        h = tuple(map(tuple,g['alternative']))
        x = describe(a,l,h,b)
        assert x[4]+x[8]==0 and not allowed(x)
        negative['windows'] += 1
        negative['raw'] += int(np.dot(x,weights[str(tone(l)%12)]['both'])>0)
    return dict(turns=out,unchanged_crossing=negative)


def main():
    rows = list(tasks())
    X = np.array([r['x'] for r in rows])
    y = np.array([r['guard'] and not r['late'] for r in rows],dtype=bool)
    pc = np.array([r['center']%12 for r in rows])
    run = dict(seed=SEED,steps=STEPS,penalty=L2,features=FEATURES,inputs={
               f.name:digest(f) for f in [HERE/'hands.py',HERE/'hands.json',HERE/'viol_gesture.py',
                                          Path(__file__),AUDIT]},weights=fit(X,y,pc))
    assert not OUTPUT.is_symlink()
    OUTPUT.write_text(json.dumps(run,indent=2)+'\n')
    weights = json.loads(OUTPUT.read_bytes())['weights']
    run.update(checks=evaluate(rows,X,y,pc,weights),catalogue=native(weights))
    OUTPUT.write_text(json.dumps(run,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(run['checks']['all'],indent=2))
    print('Output',OUTPUT,'SHA-256',digest(OUTPUT))


if __name__=='__main__':
    main()

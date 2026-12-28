"""ACoRD upper-key returns while the original bass is still sounding.

Read the fixed split and measurement rules in retouch_fit.md first.
All score and raw event data stay in memory.
"""
from collections import Counter, defaultdict
from math import log, log2
from pathlib import Path
from random import Random
from statistics import mean, median
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import within_time as source

SEED = 71773
RIDGE = .01
OUT = HERE/'retouch_fit.json'
FEATURES = ('top','bottom','octave','third','fifth','height','carry','order',
            'top_value','bottom_value','top_wait','bottom_wait')


def contacts(raw, anchors, bass, a, b, release):
    grip, interior = {}, []
    ambiguous = False
    cut = min(release, b-80000)
    for j,(p,t,u) in enumerate(raw):
        if t >= b:
            break
        if j in anchors or u <= a or u-t < 25000:
            continue
        if p <= bass and t > a:
            cut = min(cut,t)
        if p < max(48,bass+7):
            continue
        if t <= a+120000:
            grip[p] = (t,u)
        elif t < a+170000:
            ambiguous = True
        elif t < cut:
            interior.append((p,t,u))
    interior = [r for r in interior if r[1]<cut]
    groups = []
    for row in interior:
        if not groups or row[1] - groups[-1][0][1] > 45000:
            groups.append([])
        groups[-1].append(row)
    return grip, groups, cut, ambiguous


def design(grip, bass, quarters, at, a):
    """No release information in the key scores. Wait through this opportunity only."""
    keys = sorted(grip)
    order = sorted(t for t,_ in grip.values())
    value = log2(quarters)
    wait = log2((at-a)/500000)
    x = []
    for key in keys:
        top, bottom = key == keys[-1], key == keys[0]
        ts = grip[key][0]
        pc = (key-bass)%12
        x.append([top,bottom,pc==0,pc in (3,4),pc==7,(key-bass-16)/12,
                  ts<a-80000,order.index(ts)/max(len(order)-1,1),
                  top*value,bottom*value,top*wait,bottom*wait])
    return np.array(x,dtype=float)


def describe(grip, groups, bass, quarters, a, b):
    row = dict(size=len(grip), groups=len(groups))
    if not groups:
        return dict(row, kind='quiet')
    first = groups[0]
    keys = {p for p, _, _ in first}
    old, new = keys & grip.keys(), keys - grip.keys()
    kind = 'mixed' if old and new else 'return' if old else 'new'
    at = first[0][1]
    row.update(kind=kind, first_ms=(at-a)/1000, placement=(at-a)/(b-a),
               full=keys==set(grip), single=len(first)==1, original=len(old),
               octave_shift=bool(new and all(p%12 in {q%12 for q in grip} for p in new)),
               later_return=any(p in grip for g in groups[1:] for p,t,u in g),
               later_new=any(p not in grip for g in groups[1:] for p,t,u in g))
    if kind=='return' and len(first)==1:
        p,t,u = first[0]
        row.update(key_ms=(u-t)/1000, gap_ms=(t-grip[p][1])/1000,
                   spacing_ms=(t-grip[p][0])/1000, past_next=u>b,
                   old_pitch=grip[p][0]<a-80000,
                   released=sum(1 for start,end in grip.values() if end<=t),
                   next_wait_ms=(groups[1][0][1]-t)/1000 if len(groups)>1 else None)
        if len(grip)>=2:
            row.update(x=design(grip,bass,quarters,t,a), y=sorted(grip).index(p),
                       rank='top' if p==max(grip) else 'bottom' if p==min(grip) else 'inner')
    return row


def read():
    for path,digest in source.SOURCES.items():
        if source.sha256((source.ROOT/path).read_bytes()).hexdigest()!=digest:
            raise ValueError(path)
    sys.path.insert(0,str(HERE.parent/'microrhythm'))
    from pair_scan import align, scores, verified
    music = scores(source.ZIP)
    _, midi, manual, _ = align.readzip(source.ZIP)
    work_rows, counters = defaultdict(list), defaultdict(Counter)
    for take in json.loads(source.CACHE.read_text()):
        key = w, player, version = take['piece'], take['player'], take['take']
        seq = music[w]
        ids, _ = verified(seq,take['groups'],midi[key])
        if key in manual:
            assert {(s['id'], j) for s,j in zip(seq,ids) if j is not None}==manual[key]
        notes = [(p,round(t*1e6),round((t+d)*1e6)) for p,t,d in midi[key]]
        anchors = {j for j in ids if j is not None}
        c = counters[w]
        for i,(x,y) in enumerate(zip(seq,seq[1:])):
            c['all_pairs'] += 1
            if x['on']+x['d']!=y['on']:
                c['rest'] += 1
                continue
            if ids[i] is None or ids[i+1] is None:
                c['unverified'] += 1
                continue
            bass,a,release = notes[ids[i]]
            b = notes[ids[i+1]][1]
            assert a < b
            c['verified'] += 1
            grip, groups, cut, ambiguous = contacts(notes,anchors,bass,a,b,release)
            if cut <= a+170000:
                c['short_window'] += 1
            elif not grip:
                c['no_grip'] += 1
            elif ambiguous:
                c['ambiguous'] += 1
            else:
                c['clear'] += 1
                row = describe(grip,groups,bass,x['d'],a,b)
                row.update(work=w, player=player, position=i, multi=bool(x['multi']),
                           quarters=x['d'], anchored=key in manual,
                           long=x['d']>=2 and cut==b-80000 and min(release,b)-a>=1380000,
                           complete=cut==b-80000)
                if row['kind']=='return' and not row['later_new']:
                    # Preserve only relative timing and the sets for internal
                    # comparisons. Exact keys and individual rows stay local.
                    assert all(p in grip for group in groups for p,t,u in group)
                    row.update(starts=[g[0][1]-a for g in groups],room=cut-a,
                               keysets=[frozenset(p for p,t,u in g) for g in groups],
                               period=(b-a)/x['d'])
                work_rows[w].append(row)
    assert sum(c['verified'] for c in counters.values())==17003 and len(manual)==35
    return work_rows,counters


def stats(rows):
    repeat = [r for r in rows if r['kind']=='return']
    rankable = [r for r in repeat if 'x' in r]
    single = [r for r in repeat if r['single']]
    return dict(all=len(rows), first=Counter(r['kind'] for r in rows),
                returned_single=sum(r['single'] for r in repeat),
                returned_full=sum(r['full'] for r in repeat),
                only_one_return=sum(r['single'] and r['groups']==1 for r in repeat),
                no_new_pitch=sum(not r['later_new'] for r in repeat),
                returning_old_pitch=sum(r.get('old_pitch',False) for r in repeat),
                one_released_option=sum(r['released']==1 for r in rankable),
                older_only_one=sum(r['old_pitch'] and r['released']==1 for r in rankable),
                isolated_fresh_single=sum(not r['old_pitch'] and r['groups']==1 for r in single),
                new_same_class=sum(r.get('octave_shift',False) for r in rows),
                later_returns=sum(r.get('later_return',False) for r in rows),
                rankable=len(rankable), rank=Counter(r['rank'] for r in rankable),
                grip_sizes=Counter(str(r['size']) for r in rankable),
                players=len({r['player'] for r in rankable}),
                positions=len({r['position'] for r in rankable}))


def timings(rows):
    def measure(values):
        return [round(float(v),1) for v in np.percentile(values,[25,50,75])] if values else []
    single = [r for r in rows if 'key_ms' in r]
    def summary(part):
        return dict(n=len(part), overlap=sum(r['gap_ms']<0 for r in part),
                    past_next=sum(r['past_next'] for r in part),
                    **{k:measure([r[k] for r in part if r[k] is not None])
                       for k in ('first_ms','spacing_ms','gap_ms','key_ms','next_wait_ms')})
    return dict(all=summary(single),first_half=summary([r for r in single if r['placement']<.5]),
                second_half=summary([r for r in single if r['placement']>=.5]))


def _quartiles(values):
    return np.percentile(values,[25,50,75]).round(4).tolist() if values else []


def _gaps(rows):
    """One first gap per interval for the tempo comparison."""
    gaps = [r['starts'][1]-r['starts'][0] for r in rows]
    return dict(n=len(rows), locations=len({r['position'] for r in rows}),
                players=len({r['player'] for r in rows}),
                quarter_ms=_quartiles([r['period']/1000 for r in rows]),
                first_gap_ms=_quartiles([t/1000 for t in gaps]),
                first_gap_quarters=_quartiles([t/r['period'] for t,r in zip(gaps,rows)]))


def _rests(stable, half_quarter):
    """Count a fully observed interval without an attack. Quiet keys may still ring."""
    strata = defaultdict(lambda:[[],[]])
    overall = [[],[]]
    for r in stable:
        h = r['period']/2 if half_quarter else 300000
        a = r['starts']
        for j,t in enumerate(a[:2]):
            left = r['room']-t
            if left < h:
                continue
            paused = int(j+1==len(a) or a[j+1]-t>=h)
            band = 1 if left<2*h else 2 if left<4*h else 4
            strata[r['player'],r['position'],band][j].append(paused)
            overall[j].append(paused)
    common = {k:v for k,v in strata.items() if all(v)}
    diffs = [mean(b)-mean(a) for a,b in common.values()]
    return dict(first=dict(n=len(overall[0]),pauses=sum(overall[0])),
                second=dict(n=len(overall[1]),pauses=sum(overall[1])),
                shared_strata=len(common),shared_positions=len({k[1] for k in common}),
                shared_players=len({k[0] for k in common}),
                shared_change_pp=100*mean(diffs) if diffs else None)


def sequences(primary):
    stable = [r for r in primary if 'starts' in r]
    pairs = [r for r in stable if len(r['starts'])>=2]
    triples = [r for r in pairs if len(r['starts'])>=3]
    split = median(r['period'] for r in pairs) if pairs else None
    def sizes(subset):
        return dict(rows=len(subset), by_count=Counter(str(r['groups']) for r in subset),
                    individual_attack_only=sum(len(r['starts'])==1 and r['single'] for r in subset),
                    first_chord=sum(len(r['keysets'][0])>1 for r in subset),
                    players=len({r['player'] for r in subset}),
                    positions=len({r['position'] for r in subset}))
    delta = [(r['starts'][2]-r['starts'][1])-(r['starts'][1]-r['starts'][0]) for r in triples]
    return dict(stable=sizes(stable),complete=sizes([r for r in stable if r['complete']]),
                long=sizes([r for r in stable if r['long']]),
                group_sizes=Counter(str(len(p)) for r in stable for p in r['keysets']),
                first_pair_same_set=sum(r['keysets'][0]==r['keysets'][1] for r in pairs),
                first_pair_disjoint=sum(r['keysets'][0].isdisjoint(r['keysets'][1]) for r in pairs),
                first_pair_same_single=sum(len(r['keysets'][0])==1 and
                    r['keysets'][0]==r['keysets'][1] for r in pairs),
                first_gaps=_gaps(pairs), faster=_gaps([r for r in pairs if r['period']<=split]),
                slower=_gaps([r for r in pairs if r['period']>split]),
                triples=len(triples), second_gap_longer=sum(v>0 for v in delta),
                change_ms=_quartiles([x/1000 for x in delta]),
                fixed=_rests(stable,False),half_quarter=_rests(stable,True))


def checks():
    chord = [(60,0,250000),(64,0,500000),(67,0,800000)]
    def probe(extra,release=950000):
        g,groups,_,_ = contacts(chord+extra,set(),48,0,1000000,release)
        return describe(g,groups,48,1,0,1000000)
    assert probe([])['kind']=='quiet'
    assert probe([(60,500000,900000)])['rank']=='bottom'
    assert probe([(60,500000,900000)],400000)['kind']=='quiet'
    assert probe([(48,400000,850000),(60,500000,650000)])['kind']=='quiet'
    assert probe([(60,500000,900000),(69,520000,650000)])['kind']=='mixed'
    assert probe([(72,400000,700000)])['octave_shift']
    assert np.array_equal(probe([(60,500000,900000)])['x'],probe([(60,500000,550000)])['x'])
    toy = dict(player='a',position=1,room=800000,starts=[200000,400000],period=1000000)
    assert _rests([toy],False)['second']=={'n':1,'pauses':1}
    assert _rests([toy],True)['second']=={'n':0,'pauses':0}
    assert _rests([dict(toy,starts=[200000])],False)['first']=={'n':1,'pauses':1}


def weights(rows):
    counts = Counter((r['work'],r['player']) for r in rows)
    nplayers = Counter(w for w,p in counts)
    return [1/(len(nplayers)*nplayers[r['work']]*counts[r['work'],r['player']])
            for r in rows]


def softmax(x,w):
    z = x@w
    z -= z.max()
    return np.exp(z)/np.exp(z).sum()


def fit(rows, size, shuffle=False):
    assert {r['work'] for r in rows} == set(source.TRAIN)
    labels = defaultdict(list)
    for row in rows:
        labels[row['size']].append(row['y'])
    if shuffle:
        rng = Random(SEED)
        for group in labels.values():
            rng.shuffle(group)
    data = [(r['x'][:,:size],labels[r['size']].pop(0),mass)
            for r,mass in zip(rows,weights(rows))]
    w = np.zeros(size)
    for _ in range(24):
        gradient = RIDGE*w
        hessian = RIDGE*np.eye(size)
        for x,y,mass in data:
            p = softmax(x,w)
            center = p@x
            gradient += mass*(center-x[y])
            residual = x-center
            hessian += mass*(residual.T*p)@residual
        w -= np.linalg.solve(hessian,gradient)
    assert max(abs(gradient))<1.e-7
    return dict(zip(FEATURES,w.round(12).tolist()))


def probabilities(x,model):
    return softmax(x,np.array([model.get(k,0.) for k in FEATURES]))


def evaluate(rows,model):
    values = []
    for r in rows:
        p = probabilities(r['x'],model)
        assert abs(sum(p)-1)<1.e-8
        ties = (p==p.max())
        values.append((-log(p[r['y']]),float(ties[r['y']])/int(ties.sum())))
    mass = np.array(weights(rows))
    loss,acc = mass@np.array(values)
    return dict(loss=float(loss),accuracy=float(acc),n=len(values))


def compare(rows,models):
    scores = {name:evaluate(rows,model) for name,model in models.items()}
    gains = []
    for player in sorted({r['player'] for r in rows}):
        data = [r for r in rows if r['player']==player]
        gains.append(evaluate(data,models['rank'])['loss']-
                     evaluate(data,models['full'])['loss'])
    return dict(scores=scores, player_gain=gains, wins=sum(g>0 for g in gains))


def main():
    checks()
    all_rows, coverage = read()
    primary = {w:[r for r in rows if not r['multi']] for w,rows in all_rows.items()}
    summaries = {}
    for w,rows in sorted(primary.items()):
        groups = dict(primary=rows, complete=[r for r in rows if r['complete']],
                      long=[r for r in rows if r['long']],
                      multiple=[r for r in all_rows[w] if r['multi']],
                      manual=[r for r in rows if r['anchored']],
                      three=[r for r in rows if r['size']==3],
                      short=[r for r in rows if r['quarters']<1])
        summaries[str(w)] = dict(coverage=coverage[w],timings=timings(rows),
                                 sequences=sequences(rows),
                                 held_in=timings([r for r in rows if r.get('old_pitch')]),
                                 just_struck=timings([r for r in rows if r.get('old_pitch') is False]),
                                 long_timings=timings(groups['long']),
                                 **{k:stats(g) for k,g in groups.items()})
    choices = {w:[r for r in rows if 'x' in r] for w,rows in primary.items()}
    training = [r for w in source.TRAIN for r in choices[w]]
    eligible = len(training)>=40 and all(
        (s['players']>=3 and s['positions']>=5 and s['rankable']>=10)
        for w in source.CHECK for s in [summaries[str(w)]['primary']])
    result = dict(sources=source.SOURCES,seed=SEED,ridge=RIDGE,steps=24,features=FEATURES,
                  code=source.sha256(Path(__file__).read_bytes()).hexdigest(),
                  train=source.TRAIN,diagnostics=source.CHECK,
                  work=summaries, eligible=eligible, decision='insufficient coverage')
    if eligible:
        models = dict(uniform={},top={'top':log(4)},bottom={'bottom':log(4)},
                      rank=fit(training,2),shuffled=fit(training,len(FEATURES),True),
                      full=fit(training,len(FEATURES)))
        scores = {str(w):compare(choices[w],models) for w in sorted(choices)}
        passes = all(s['full']['loss'] < v['loss'] for w in source.CHECK
                     for s in [scores[str(w)]['scores']] for k,v in s.items() if k!='full')
        result.update(models=models,comparisons=scores,decision='conditional only' if passes else 'hold')
        for w,d in scores.items():
            print(w,{k:round(v['loss'],4) for k,v in d['scores'].items()},d['wins'])
    raw = json.dumps(result,sort_keys=True,indent=1)+'\n'
    OUT.write_text(raw)
    loaded = json.loads(OUT.read_bytes())
    assert loaded==json.loads(raw)
    if eligible:
        for w in source.CHECK:
            assert compare(choices[w],loaded['models'])==loaded['comparisons'][str(w)]
    print(result['decision'], source.sha256(OUT.read_bytes()).hexdigest())


if __name__=='__main__':
    main()

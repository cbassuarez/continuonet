"""A small, positive-only reference distribution for a whole set of variations.

Fit with python3 -B longform.py [path/to/studies/variation]. Inference needs
only NumPy and models/longform.json. No shorthand for texture, ornament,
cycle index from a plan, or action ID enters the reward. This measures
similarity to three *written* works. It cannot judge harmony, motor safety,
or whether an improvised performance is convincing.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
MODEL = HERE / 'models/longform.json'
REPORT = HERE / 'results/longform-stats.json'
ATTACK_EPS = .055
ROLL_Q = .40
ROLL_GAP_Q = .22
ROLL_HOLD_Q = .09
AXES = ('log2_attack_rate', 'log2_mean_sounding_keys', 'mean_attack_pitch', 'chord_fraction')
FEATURES = ('step_rate', 'step_fullness', 'step_register', 'step_chord_share',
            'rate_drift', 'fullness_drift', 'rate_arch', 'fullness_arch',
            'rate_fullness_separation', 'step_vs_span', 'return_distance')
# Floors prevent certainty from two or three works. These are modeling
# assumptions in normalized coordinates, not keyboard action measurements.
FLOOR = np.array([.28]*4 + [.45]*4 + [.25, .22, .30])


def _describe(notes, q):
    # Merge overlapping unisons for the time integral, but retain the
    # attacks. Anchor a cluster on the first finger, so a run of fast
    # notes cannot be chained into a single arbitrarily long chord.
    keys = {}
    attacks = chords = n = pitch = 0
    held = 0.
    anchor = -math.inf
    previous = -math.inf
    release = math.inf
    fingers = set()
    for p, on, off, _ in sorted(notes, key=lambda e: e[1]):
        if on >= q or off <= on or off <= 0:
            continue
        held += max(0., min(q, off) - max(0., on, keys.get(p, 0.)))
        keys[p] = max(off, keys.get(p, 0.))
        if on < 0:  # carried across the cut
            continue
        # Permit wider spreads only when the earlier fingers are
        # still down. A trill alternating short releases stays a run.
        spreading = (p not in fingers and on - anchor <= ROLL_Q
                     and on - previous <= ROLL_GAP_Q and release >= on + ROLL_HOLD_Q)
        if on - anchor > ATTACK_EPS and not spreading:
            anchor = on
            release = math.inf
            fingers.clear()
            attacks += 1
        previous = on
        release = min(release, off)
        if p not in fingers:
            chords += len(fingers) == 1
            fingers.add(p)
            n += 1
            pitch += p
    if not n:
        raise ValueError('No attacks inside a variation')
    return [math.log2(attacks/q), math.log2(max(.01, held/q)), pitch/n, chords/attacks]


def _describe_run(cycles, quarters):
    if quarters is None:
        # Repeated grounds share a length. A stray overhanging release
        # should not change the measured speed of an individual variation.
        ends = sorted(max(note[2] for note in notes) for notes in cycles)
        quarters = max(.25, round(ends[len(ends)//2]*4)/4)
    return np.array([_describe(notes, quarters) for notes in cycles])


def _features(x, units):
    # All coordinates are differences within the same performance.
    # A register transposition or uniform rate change cancels out.
    z = (x - x.mean(0)) / units
    steps = np.diff(z, axis=0)
    size = np.sqrt((steps**2).mean(1))
    # Compare the outer thirds to the middle, separating directional
    # progression from a crest or a trough. Do not prescribe a climax.
    n = len(z)
    k = max(1, n//3)
    first, last = z[:k, :2].mean(0), z[-k:, :2].mean(0)
    center = z[k:n-k, :2].mean(0) if n > 2 else (first + last)/2
    span = np.sqrt((z*z).mean() * (2*n/(n-1)))
    # Only non-neighbors qualify as returns. Exact later reprises are fine.
    if n > 2:
        d = np.sqrt(((z[:, None] - z)**2).mean(2))
        d[np.triu_indices(n, -1)] = np.inf
        returns = d[2:].min(1).mean()
    else:
        returns = 0.
    f = np.concatenate([np.abs(steps).mean(0), last - first,
                        center - (first + last)/2,
                        [np.abs(steps[:, 0] - steps[:, 1]).mean(),
                         size.mean()/max(.01, span), returns]])
    # A smooth local penalty for cloning a pass or making an outsize
    # jump, including those hidden by averages across the full piece.
    return f, size


def _fit(works):
    # Each score has one vote, regardless of length or number of notes.
    units = np.sqrt(np.mean([np.mean(np.diff(x, axis=0)**2, axis=0) for x in works], axis=0))
    units = np.maximum(units, [.15, .15, 2., .08])
    refs = [_features(x, units) for x in works]
    f = np.stack([r[0] for r in refs])
    lower, upper = np.mean([np.quantile(s, [.1, .9]) for _, s in refs], axis=0)
    return dict(units=units.tolist(), mean=f.mean(0).tolist(),
                sd=np.sqrt(f.var(0) + FLOOR**2).tolist(),
                small=float(lower), large=float(upper))


def _params(m):
    return tuple(np.asarray(m[k]) for k in ('units','mean','sd')) + (m['small'], m['large'])


def _reward(x, params):
    units, mean, sd, small, large = params
    f, size = _features(x, units)
    # Student-like robust distance with regularized diagonal variance.
    # Relative, not an estimate of the probability a human played it.
    residual = np.log1p(((f-mean)/sd)**2)
    dist = .35*residual[:4].mean() + .4*residual[4:8].mean() + .25*residual[8:].mean()
    flat = np.maximum(0., 1 - size/max(.01, small))
    jump = np.maximum(0., size/max(.01, large) - 1)
    return math.exp(-dist - (flat**2 + np.log1p(jump**2)).mean())


@lru_cache(maxsize=1)
def _load():
    return _params(json.loads(MODEL.read_text())['fit'])


def score(cycles, quarters=None):
    """Return [0,1] affinity. One pass gives no variation evidence (0).

    Input is ordered passes of (MIDI, on_q, off_q, bass_flag), in local
    quarters. Pass the known common length when possible. The written
    bass counts once alongside other fingers. No staff labels required.
    """
    if len(cycles) < 2 or any(not len(c) for c in cycles):
        return 0.
    return _reward(_describe_run(cycles, quarters), _load())


def _read(folder):
    spec = importlib.util.spec_from_file_location('variation_sources', folder/'measure.py')
    src = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)  # verifies the pinned archive members
    layouts = src.build()  # also verifies the Bach MIDI and source boundaries
    if layouts != json.loads((folder/'series.json').read_text()):
        raise ValueError('The saved sections differ from freshly parsed sources')
    bach, couperin = src.bach(), src.dcml('couperin', 'c03n08_chaconne_legere')
    out = {}
    for piece in layouts:
        rows = []
        for i, c in enumerate(piece['cycles']):
            name = piece['id']
            if name == 'hwv430d':
                section = 'Aria' if i == 0 else f'Var{i}'
                events = src.dcml('handel', 'hwv430d_Grobschmied_'+section)
            else:
                events = {'bwv582': bach, 'couperin3': couperin}[name]
            a, q = c['start_q'], c['quarters']
            notes = [(p, float(on-a), float(off-a), staff != 0)
                     for on, off, p, staff in events if on < a+q and off > a]
            rows.append(_describe(notes, q))
        out[name] = np.array(rows)
    assert {k: len(v) for k,v in out.items()} == {'bwv582':21,'hwv430d':6,'couperin3':10}
    return out, src.record['urls']


def _check(works):
    # Entire works are excluded, including feature scaling and quantiles.
    # Controls are never used for fitting. Permutations preserve every
    # individual pass, their number, and all marginal distributions.
    rng = np.random.default_rng(831)
    result = {}
    for key, x in works.items():
        p = _params(_fit([rows for name,rows in works.items() if name != key]))
        actual = _reward(x, p)
        chance = []
        while len(chance) < 256:
            order = rng.permutation(len(x))
            if np.any(order != np.arange(len(x))):
                chance.append(_reward(x[order], p))
        result[key] = dict(original=actual, reversed=_reward(x[::-1], p),
                           same_opening_repeated=_reward(x*0+x[0], p),
                           doubled_contrasts=_reward(2*x, p),
                           shuffled_median=float(np.median(chance)),
                           wins_vs_256_shuffles=sum(actual > v for v in chance))
    return result


def train(folder):
    works, urls = _read(folder)
    metadata = dict(
        format=1, axes=AXES, features=FEATURES,
        grouping_quarters=dict(unison=ATTACK_EPS, max_spread=ROLL_Q,
                               max_gap=ROLL_GAP_Q, min_overlap=ROLL_HOLD_Q),
        scope='Small written-score proxy, 3 works, 37 sections, 34 transitions. No measured improvised playing.',
        changes='Segmented written notes, merged overlapping unisons, clustered attacks, fitted moments of within-score movement.',
        works={'bwv582':'Mutopia 741, Urs Metzger, public domain. 21 statements before fugue.',
               'hwv430d':'DCML Handel keyboard, DOI 10.5281/zenodo.14996996, von Bülow edition. Aria and 5 variations.',
               'couperin3':'DCML Concerts Royaux, DOI 10.5281/zenodo.15027239. Chaconne légère, 10 unequal episodes and refrain sections.'},
        credits='DCML data by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier.',
        terms='CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/ for derived model and measurements.',
        sources=urls, sha256={n:hashlib.sha256((folder/n).read_bytes()).hexdigest()
                              for n in ('scores.zip', 'measure.py', 'series.json')})
    model = dict(**metadata, fit=_fit(list(works.values())))
    report = dict(**metadata, leave_one_work_out=_check(works),
                  controls='Seed 831, 256 nonidentity permutations per held-out work with replacement. Doubled contrasts multiply all within-work descriptor differences by two. Controls are dependent, not new examples.',
                  training_rows={k:x.tolist() for k,x in works.items()})
    for path, obj in [(MODEL, model), (REPORT, report)]:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    _load.cache_clear()
    print(json.dumps(report['leave_one_work_out'], indent=2))


if __name__ == '__main__':
    default = HERE/'studies/variation'
    if not default.is_dir():
        default = HERE.parent/'v5/studies/variation'
    train(Path(sys.argv[1]) if len(sys.argv)>1 else default)

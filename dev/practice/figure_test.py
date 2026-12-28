"""Five-D feedback case. Audit the hand, the issued intervals and the sample decay."""
from contextlib import ExitStack, nullcontext
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'pretrain/round116')]
from decay116 import measure
from harmonic_ablation import SEEDS, AMOUNTS, circuits
from passage_audit import LOCAL, load, request
from speaking_test import inspect, preview

ROOT = LOCAL / 'figure'


def balance(upper, left, stop, meter, envelopes):
    # Only the dry key while it is down. Relative levels are proxies. There is
    # no claim to measure the perceptual threshold or the player's room here.
    t = np.arange(.0125, stop, .025)
    db = np.full((12, len(t)), -150.)
    for n in upper + left:
        m = n['m']
        if n['on'] >= stop:
            continue
        duration, curve = envelopes[m]
        age = t - n['on']
        where = (age >= 0) & (age < duration) & (t < n['off'])
        idx = np.rint((age[where] - .05) / .025).astype(int).clip(0, len(curve)-1)
        power = curve[idx] + meter['keys'][m]['peak']
        db[m % 12, where] = np.maximum(power, db[m % 12, where])
    d, f, a = db[[2, 5, 9]]
    active = db.max(axis=0) > -55
    return dict(thirdBelowBoth=round(np.sum((np.minimum(d,a)>-55) & (f < np.minimum(d, a)-12))*.025, 3),
                thirdBehind=round(np.sum(active & (f < np.maximum(d, a)-12))*.025, 3),
                fifthBehind=round(np.sum(active & (a < np.maximum(d, f)-12))*.025, 3),
                fifthAboveRoot=round(np.sum((a > -55) & (a > d+12))*.025, 3),
                bothClear=round(np.sum(active & (f >= np.maximum(d, a)-12) &
                                       (a >= np.maximum(d, f)-12))*.025, 3))


def check(api, cfg, meter, env):
    r = inspect(api, 'pedal', cfg)
    assert r['played'] == cfg['seed']
    assert [(x['tick'], x['m']) for x in r['left'] if x['tick'] < 19200] == [(j*3840, 50) for j in range(5)]
    upper = r['upper']
    other = [x['m'] for x in upper if x['m'] % 12 not in (2,5,9)]
    active = circuits(upper, 60)
    return dict(hash=r['sha256'], verified=r['verified'], upper=len(upper), foreign=other,
                chords=[s['figure'] for s in r['slots']], attacks=[(x['m'],round(x['on'],4)) for x in upper],
                both=[sum(any(x['m'] % 12 == pc and j*3840 <= x['tick'] < (j+1)*3840
                              for x in upper) for pc in (5,9)) for j in range(5)],
                gap=r['window']['longestAttackGap'], turns=r['window']['turns'],
                cycles=active['twice'], chances=active['chances'],
                **balance(upper, r['left'], r['bass'][5], meter, env))


def main():
    assert preview.FIGURE and __debug__
    cfg = request()
    api, meta = load(None)
    meter, env = measure()
    out = ROOT / meta['session'][:12]
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in SEEDS:
        for amount in ((0,) + AMOUNTS if seed == SEEDS[0] else AMOUNTS):
            req = dict(cfg, seed=seed, florid=amount)
            row = dict(amount=amount, seed=seed)
            for label in ('written', 'trial'):
                # Same grip control, with the earlier harmonic rewrite withdrawn.
                policy = api['figure_support']
                with ExitStack() as changes:
                    if label == 'written':
                        changes.enter_context(patch.object(policy, 'policy', lambda c,a: nullcontext()))
                        changes.enter_context(patch.object(api['pedal_improv'], 'propose', lambda c: None))
                    row[label] = check(api, req, meter, env)
            assert not row['trial']['foreign'] and row['trial']['chords'] == ['_']*5
            if not amount:
                assert row['written']['hash'] == row['trial']['hash']
            elif seed == SEEDS[0]:
                assert row['trial']['both'] == [2]*5
                assert row['trial']['gap'] < 3 and not row['trial']['turns']
            rows.append(row)
        print(seed, flush=True)
    (out / 'outline.json').write_text(json.dumps(dict(**meta,rows=rows), indent=1)+'\n')
    for label in ('written', 'trial'):
        for amount in AMOUNTS:
            summaries = [r[label] for r in rows if r['amount'] == amount]
            print(label, amount, {k: round(float(sum(x[k] for x in summaries))/len(summaries), 2)
                  for k in ('upper','gap','cycles','thirdBelowBoth','thirdBehind','fifthBehind','fifthAboveRoot','bothClear')},
                  sum(x['both'].count(2) for x in summaries), 'of 60 bars')
    print(out)


if __name__ == '__main__':
    main()

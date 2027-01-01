"""Run with python -IB verify_rounds.py /path/to/player-02b7d57f2435.

Works in memory. The optional second argument is the repository pretrain
directory for reconciling the historical count independently.
"""
import csv
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(root, pretrain=None):
    if not sys.dont_write_bytecode or not __debug__:
        raise ValueError("Use -B without -O")
    audit = module(Path(__file__).with_name('rounds.py')).audit
    rows = audit(root)
    assert rows == audit(root)
    assert len({(r['path'], r['component']) for r in rows}) == len(rows)
    assert json.loads(json.dumps(rows)) == rows
    for r in rows:
        assert r["evidence"] and (root / r['path']).is_file()
        assert all(type(r[k]) is int and r[k] >= 0 for k in ('count', 'table', 'calibration', 'inactive'))
        assert r['inactive'] <= r['count']
    sums = [sum(r[k] for r in rows) for k in ('count','inactive','table','calibration')]
    assert sums == [15037, 520, 2188, 209]
    assert sum(r['count'] for r in rows if r['optional']) == 180+3+23+92+5+170+22
    assert sum(r['count'] for r in rows if not r['optional']) == 14542
    assert sum(r['count'] - r['inactive'] for r in rows) == 14517
    # Tampering with a Python module invalidates this audit even if every weight is intact.
    original = Path.read_bytes
    target = root / 'r110/divide110.py'
    with patch.object(Path, 'read_bytes', lambda path: original(path) + (b' ' if path == target else b'')):
        try:
            audit(root)
        except ValueError as exc:
            assert 'divide110.py' in str(exc)
        else:
            raise AssertionError("Changed source accepted")
    # Independent player decoder and forward step. Perturb all ignored outputs
    # heavily and check that neither the state nor the rhythm predictions move.
    law = module(root / 'r110/law98.py')
    codec = module(root / 'r110/codec99.py')
    v = codec.unpack(json.loads((root / 'r110/pulse108.json').read_bytes()))
    w = {k: a.copy() for k, a in v.items()}
    assert sum(a.size for a in v.values()) == 8320
    size = 0
    for k in ('D', 'V', 'c'):
        tail = w[k][..., law.RHYTHMS:]
        size += tail.size
        tail[:] += 8
    assert size == 520
    h = j = np.zeros(32, np.float32)
    changed = False
    for x in np.random.default_rng(183).normal(size=(12, 71)).astype(np.float32):
        y, h = law.one(x, h, v)
        z, j = law.one(x, j, w)
        assert np.array_equal(h, j)
        a, b = map(law.probabilities, (y, z))
        assert np.array_equal(a[:11], b[:11])
        changed |= not np.array_equal(a[11:], b[11:])
    assert changed
    # Counterfactuals use only these pure isolated ranking functions.
    returns = module(root / 'r025/returns/returns25.py')
    def forecast():
        return returns.predict(.5, 0, '3/4', (0,1,0,1), 1, 8)
    ref = forecast()
    with patch.dict(returns._load(), recent=[50.]*7):
        test = forecast()
        assert test['recent'] != ref['recent'] and test['delta_logit'] == ref['delta_logit']
    with patch.dict(returns._load(), score=[50.]*4):
        assert forecast()['delta_logit'] != ref['delta_logit']
    rank = module(root / 'r174/pickup/rank.py')
    x = [1.,0.,0.,0.,0.,0.,0.,0.]
    def order():
        return rank.order(x, sorted(rank.TEXTURE), .8)
    ref = order()
    assert ref and 'pair' not in ref
    with patch.dict(rank.TEXTURE['pair'], coef=[999.]*8):
        assert order() == ref
    if pretrain is not None:
        with (pretrain / 'round053/scale/inventory.tsv').open() as f:
            inventory = csv.DictReader(f, delimiter='\t')
            early = sum(int(r['fit']) for r in inventory if r['R052'] == '1' and r['asset'].startswith('r0'))
        later = json.loads((pretrain / 'round104/parameters.json').read_bytes())['additional']
        assert early == 7415 and later == 985
        remove = 923 + 243 + 80 + 168 + 26 + 92 + 7 + 174 + 94 + 21 + 3 + 4
        new = 2 + 21 + 24 + 33 + 5 + 10
        assert early + later + 8320 + 57 - remove + new == sums[0]
    print(f"R183 verified, {len(rows)} rows, {sums[0]} coefficients, {sums[1]} inactive, "
          f"{sums[2]} empirical cells, {sums[3]} calibration values")


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))

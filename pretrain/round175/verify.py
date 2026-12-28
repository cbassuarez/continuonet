"""Check the local listening release and exercise the tenor path on artificial layers."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np


HERE = Path(__file__).resolve().parent


def check(condition, label):
    if not condition:
        raise ValueError(label)


def verify(player):
    release = json.loads((HERE / 'release.json').read_bytes())
    evaluation = json.loads((HERE / 'evaluation.json').read_bytes())
    candidate = json.loads((HERE / 'candidate.json').read_bytes())
    manifest = json.loads((player / 'r175/manifest.json').read_bytes())
    check(release['checkpoint'] == evaluation['checkpoint'] == manifest['sha256'] ==
          candidate['checkpoint'], 'Wrong reader')
    check(sha256(player.with_suffix('.zip').read_bytes()).hexdigest() ==
          candidate['after_sha256'] == release['archive'] == evaluation['archive'], 'Archive')
    for name, expected in manifest['files'].items():
        check(sha256((player / name).read_bytes()).hexdigest() == expected, name)
    rows = evaluation['comparisons']
    check({(r['instrument'], r['seed']) for r in rows} ==
          {(i, s) for i in ('organ', 'harpsichord') for s in (71102, 71107)}
          and len(rows) == 4, 'Keyboard pairs')
    for row in rows:
        check(row['same_adapter'] and row['adapter'] == release['assets']['bridge.py']
              and row['archive'] == release['archive'] and row['parent'] == candidate['parent']
              and row['played'] == row['requests'] == 39 and row['replay']
              and not row['different'] and not row['refused'], 'Preset comparison')
    check(sum(row['keys'] for row in rows) == 28770, 'Contact count')

    sys.path.insert(0, str(player))
    os.chdir(player)
    import reader
    from r174 import spacing
    check(Path(reader.__file__).resolve().parent == player, 'Wrong import')
    slots = [SimpleNamespace(event=i, b=48) for i in range(3)]
    near, far = (60, 64, 67), (67, 72, 76)
    layers = [(near, far)] * 3
    opening = np.array([.3, .7])
    def choose(path, edges, octaves=(), options=layers):
        graph = []
        chosen = spacing.condition(slots, path, options, edges, opening, graph,
                                   np.random.default_rng(105), octaves)
        check(len(graph) == 3, 'Solver graph')
        return chosen
    free = [np.ones((2, 2))] * 2
    check(choose([near, far, near], free) == [near] * 3, 'Isolated substitution')
    check(choose([far, near, near], free, (0,)) == [far, near, near], 'Left octave')
    check(choose([far] * 3, free) == [near] * 3, 'Consecutive wide grips')
    check(choose([near, far, near], [np.ones((2, 1)), np.ones((1, 2))],
                 options=[layers[0], (far,), layers[2]]) == [near, far, near], 'Empty close vocabulary')
    check(layers == [(near, far)] * 3 and np.allclose(opening, [.3, .7]), 'Mutated input')

    take = reader.chains(text='C3*4 | F3*4 | G3*4 | C3*4', key='C', meter='4/4',
                         bpm=84, passes=1, instrument='harpsichord', seed=71102)
    check(sha256(reader.verified24(take)).hexdigest() == evaluation['example']['midi'], 'Example MIDI')
    check(len(reader.performance(take)['contacts']) == evaluation['example']['contacts'], 'Example keys')
    print('R175 archive, comparisons, tenor paths and model-card example passed')


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())

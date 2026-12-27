"""Fixed engineering panel. Treat these prompts as development examples."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIAL = ROOT / 'local/pretrain/round-021/trial'
OUT = ROOT / 'local/round022'
PASSAGES = [('C', 'C3*4 | F3*4 | G3*4 | C3*4 | A2*4 | D3*4 | G2*4 | C3*4'),
            ('Dm', 'D3*4 | Bb2*4 | A2:5#3*4 | D3*4 | F3*4 | G2*4 | A2:5#3*4 | D3*4')]


def job(seed, case=None, passes=1):
    key, text = case or PASSAGES[(seed - 1) % 2]
    return dict(config=dict(text=text, key=key, seed=seed, bpm=80, passes=passes,
                            meter=4, instrument='harpsichord', cadences='mr09',
                            timing='micro', closing='key'), placement='free', style='unspecified')


def load(player):
    player = Path(player).resolve()
    os.chdir(player)
    sys.path[:0] = [str(player / 'mr06'), str(player)]
    import perform
    return perform.respond


if __name__ == '__main__':
    from travel import measure
    respond = load(TRIAL)
    with (OUT / 'sweep.jsonl').open('w') as log:
        for seed in range(1, 65):
            try:
                p = respond(job(seed))
                row = dict(sha=p['mr06']['sha256'], move=measure(p, 4),
                           goal=p['structure'][4]['voicing'], previous=p['structure'][3]['voicing'])
            except (ValueError, AssertionError, RuntimeError) as ex:
                row = dict(error=str(ex)[:300])
            print(json.dumps(dict(seed=seed, **row), default=lambda x: x.tolist()), file=log, flush=True)

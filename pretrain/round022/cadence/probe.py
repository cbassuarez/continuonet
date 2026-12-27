"""Research runner. The runtime modules need only the R021 trial and weights.json."""
from contextlib import redirect_stdout
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TRIAL = ROOT/'local/pretrain/round-021/trial'


def run(config, mode='learned', landings=None):
    # Run only in this dedicated process since R021 owns imports and cwd.
    sys.path[:0] = [str(TRIAL/'mr06'),str(TRIAL),str(ROOT)]
    os.chdir(TRIAL)
    from pretrain.round022.cadence.worker import handle
    import perform
    c = dict(config)
    job = dict(style=c.pop('style','unspecified'),placement='free',study='',
               config=dict(c,cadences='mr09'))
    with redirect_stdout(sys.stderr):
        return handle(job,perform.respond,mode,landings)


if __name__=='__main__':
    result = run(**json.load(sys.stdin))
    json.dump(result, sys.stdout, allow_nan=False, default=lambda v:v.tolist())

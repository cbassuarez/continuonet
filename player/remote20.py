"""Older ornament label alone. Retain the complete pulse memory."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import distant20 as d,compare20

def run(seed):
    cfg=dict(compare20.prompts()['passacaglia'],passes=7,seed=seed)
    return d.test(str(seed),cfg,d.Placement)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2)as pool:rows=list(pool.map(run,range(584,596)))
    eligible=[r for r in rows if r['eligible']]
    doc=dict(trials=len(rows),eligible=len(eligible),probabilities=sum(bool(r['changes_in_probabilities'])for r in eligible),
             changed=sum(bool(r['changed'])for r in eligible),pitch_changes=sum(bool(r['pitch_changes'])for r in eligible))
    print(doc,flush=True)
    Path('results/remote20.json').write_text(json.dumps(dict(summary=doc,rows=rows),indent=1))

"""A separate, post-panel diagnostic for no-common-tone transitions."""
from collections import Counter
import json
from pathlib import Path
import sys
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel


def configs():
    for amount in (1,0):
        for seed in range(24031,24043):
            for instrument in ('harpsichord','organ'):
                for arm in ('near','shift','thin','breath'):
                    cfg = dict(text='C3*4 | F3*4 | G3*4 | C3*4 | D3*4 | F2*4 | G2*4 | C3*4',
                               key='C', bpm=80, meter=4, seed=seed, timing='micro', instrument=instrument,
                               school='continuo', florid=amount, closing='key', study=dict(mode=arm,event=4))
                    yield 'clause', 'C_Dm_'+str(amount), arm, cfg


def main():
    if sys.argv[1:] == ['--inside']:
        sys.path.insert(0, str(Path.cwd()))
        panel.configs = configs
        print(json.dumps(panel.run_panel(),allow_nan=False))
        return
    data = panel.isolated(study='search')
    rows = data['results']
    path = panel.OUT/'search.json'
    path.write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
    result = dict(archive=panel.DIGEST, attempted=len(rows), declined=sum('declined' in r for r in rows),
                  rows_sha256=sha256(path.read_bytes()).hexdigest(), by_amount={})
    for amount in (1,0):
        group = [r for r in rows if r['id'][0].endswith(str(amount))]
        summary = result['by_amount'][amount] = {}
        for arm in ('shift','thin','breath'):
            offered = [r for r in group if r['id'][-1]==arm]
            changed = [r for r in offered if r.get('changed')]
            strict = [r for r in changed if r['strict']]
            summary[arm] = dict(attempted=len(offered), changed=len(changed),
                basic=sum(not r['errors'] for r in changed), strict=len(strict),
                errors=Counter(k for r in changed for k in r['errors']),
                observed_breath=sum(r['breath'] for r in strict),
                observed_reduction=sum(r['reduced'] for r in strict), first=strict[:1])
            print(amount,arm,summary[arm])
    (panel.HERE/'search.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()

"""Same-seed score and continuation checks on the mounted handoff reader."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handoff_test import pair, load, request, OUT, preview
from preset_speaking import PIECES, LEVELS, SEEDS, observe, HERE, audit
from passage_joins import stream

if __name__ == '__main__':
    assert preview.HANDOFF and __debug__
    scores = json.loads(subprocess.check_output(['node', HERE/'catalog_test.mjs','--scores'],cwd=audit.ROOT))
    api, meta = load(None)
    report = dict(**meta, catalog=[], stream=[])
    stream(api, dict(request(), seed=71111,closing='key'), report)
    for name,(title,*_) in PIECES.items():
        def measure(api, cfg):
            result = observe(api,name,cfg)
            return {k:result[k] for k in ('midi','verified','played','bass','slots','left')}
        for seed in SEEDS:
            for level in LEVELS:
                cfg = dict(scores[title],seed=seed,florid=level,instrument='harpsichord')
                row = pair(api,cfg,measure)
                assert row['control']['left']==row['trial']['left']
                assert row['control']['bass']==row['trial']['bass']
                if name=='Leonarda':
                    assert row['control']['slots']==row['trial']['slots']
                report['catalog'].append(dict(name=name,**row))
        print(name,'verified',flush=True)
    dest=OUT/meta['session'][:12]
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'catalog.json').write_text(json.dumps(report,indent=1)+'\n')
    print('changed',[(r['name'],r['seed'],r['level'],r['added']) for r in report['catalog'] if r['added']])

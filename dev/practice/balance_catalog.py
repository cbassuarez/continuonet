"""Score-level regressions in the complete keyboard practice trial."""
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
from passage_joins import stream
from preset_speaking import PIECES,LEVELS,SEEDS,observe,audit
from balance_issued import BASE,proof


def sample(api,name,cfg,native):
    schedule=[]
    def read(**kwargs):
        performance=native(**kwargs)
        schedule.append(performance)
        return performance
    with patch.object(api['reader'],'chains',read):
        row=observe(api,name,cfg)
    from declined_split import witness
    assert row['played']==cfg['seed']
    return row,witness(schedule[-1])


def main():
    assert __debug__ and preview.BALANCE
    scores=json.loads(subprocess.check_output(['node',HERE/'catalog_test.mjs','--scores'],cwd=audit.ROOT))
    api,meta=audit.load(None)
    reader=api['reader']
    native=reader.chains
    report=dict(**meta,catalog=[],stream=[])
    with patch.object(api['inner_balance'],'offers',side_effect=AssertionError('joined reading')):
        stream(api,dict(audit.request(),seed=71111,closing='key'),report)
    print('checked the four joined readings',flush=True)
    for name,(title,*_) in PIECES.items():
        for seed in SEEDS:
            for level in LEVELS:
                c=dict(scores[title],seed=seed,florid=level,instrument='harpsichord')
                x,a=sample(api,name,c,native.__wrapped__)
                y,b=sample(api,name,c,native)
                assert x['bass']==y['bass'] and x['left']==y['left']
                delta=proof(a,b)
                if name=='Leonarda':
                    assert x['slots']==y['slots'] and x['upper']==y['upper']
                if name=='Strozzi':
                    assert all(r['m']%12 in (4,7,11) for r in y['upper'])
                report['catalog'].append(dict(name=name,seed=seed,level=level,
                    control=x['midi'],trial=y['midi'],extra=delta,opening=x['upper']!=y['upper']))
                print(name,seed,level,delta and delta['m'],flush=True)
    dest=BASE/meta['session'][:12]
    dest.mkdir(exist_ok=True)
    (dest/'catalog.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':main()

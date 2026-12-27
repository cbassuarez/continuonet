"""Check paired controls and count distinct intervening trajectories by lag."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'local/round027/earlier'


def main():
    summary=json.loads((HERE/'results.json').read_bytes())
    rows=json.loads((OUT/'pairs.json').read_bytes())
    c=summary['counts']
    assert c['takes']==64 and c['targets']==239
    assert len(rows)==c['pairs'] and len({r['stroke'] for r in rows})==c['one_flag']
    for r in rows:
        assert r['target']-r['cue']==r['lag'] and r['lag'] in (8,16)
        assert r['source']!=r['stroke'] and sorted(r['flags'])==[0,1]
        assert r['correction'][1]-r['correction'][0]==r['delta']
        assert set(r['controls'])=={'timing','recent','prior-muted','cue-muted'}
        assert len(r['draws'])==2 and all(r['draws'])
    for lag in (8,16):
        subset=[r for r in rows if r['lag']==lag]
        strict=[r for r in subset if r['strict']]
        assert len(strict)==summary['by_lag'][str(lag)]['strict']
        diffs=[abs(r['delta']) for r in strict]
        print(lag,len(subset),len(strict),len({(r['source'],r['cue']) for r in strict}),
              Counter(r['mode'] for r in strict),median(diffs) if diffs else None,
              max(diffs,default=None),sum(r['possible'] for r in strict))
    assert all(r['delta']>0 and not r['possible'] and r['flags']==[0,1] for r in rows)
    assert all(r['draws'][0]==r['draws'][1] and len(r['draws'][0])==1 for r in rows)


if __name__=='__main__':
    main()

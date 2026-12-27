"""Independent window algebra and overlap checks. No fitting or per-take output."""
import sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import lag51 as lag
raw=json.loads((D/'results.json').read_bytes())
assert raw['shas']['lag51.py']==lag.prev.sha((D/'lag51.py').read_bytes())
assert raw['shas']['PLAN.md']==lag.prev.sha((D/'PLAN.md').read_bytes())
w=raw['works']
for d in lag.LAGS:
    seq=dict(enumerate(range(d)))
    seq.update({d+i:i for i in range(d)})
    assert lag.matching(seq,d,d)==1
    assert lag.matching(seq,2*d-1,d)==d
    del seq[0]
    assert lag.matching(seq,2*d-1,d)==d-1
    seq[1]=None
    assert lag.matching(seq,2*d-1,d)==d-2
for name,row in w.items():
    prev=10_000
    for d in lag.LAGS:
        r=row[str(d)]
        assert r['two_blocks']['n']<=r['prefix']['n']<=r['endpoint']['n']<=r['duration']['n']<=r['all']['n']<=prev
        prev=r['all']['n']
        for key in ('endpoint','prefix','two_blocks'):assert r[key]['sites']<=r['written'][key]
        if name in ('4','5') and r['all']['n']:
            g=r['all']
            for mode in lag.MODELS[1:]:
                assert abs(g[mode]['loss']-g['full']['loss']-g[mode]['gain_full'])<2e-8
    if name in ('4','5'):
        # On this sample the retained 8-deep sets are identical at 4, 6, 7.
        # They are all subsets of depth 8, and have the same size at 8.
        base=row['8']['duration']
        for d in ('4','6','7'):
            bank=row[d]['depth8']
            for key in set(base)-{'muted','active','varied'}:assert base[key]==bank[key]
        assert sum(v['written']['prefix'] for v in row.values())==0
assert sum(v['two_blocks']['sites'] for r in w.values() for v in r.values())==1
assert w['2']['4']['two_blocks']['n']==26
print('Verified all work and distance counts, paired differences and equal-depth control.')

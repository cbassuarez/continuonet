"""Detector controls on artificial contact intervals, plus recorded count invariants."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import one,loose,repeated_bound,HERE,ROOT,ps


def check():
    assert __debug__ and sys.dont_write_bytecode
    hosts=[0]
    m=[60,61,60,61,60]
    on=[0,.30,.40,.50,.60]
    off=[.31,.39,.51,.59,.85]
    ids=list(range(5))
    assert one(ids,on,off,m,0)==ids
    assert one(ids[:3],on,off,m,0)==ids[:3]
    assert one(ids[:4],on,off,m,0)=='unfinished'
    assert one(ids,on,off,[60,61,60,59,60],0)=='continued'
    assert one(ids,on,[.40,*off[1:]],m,0)=='gap'
    assert one(ids,on,[.10,*off[1:]],m,0)=='gap'
    assert one(ids,on,off,[60,61,62,61,60],0)=='shape'
    assert one(ids+[5],on+[.12],off+[.31],m+[63],0)=='competing'
    active=[0,7]
    assert loose(hosts,ids,active,on,m,.631)=={'loose_one_or_more'}
    assert loose(hosts,ids,active,on,m,.633)=={'loose_one_or_more','loose_two_or_more'}
    assert not loose(hosts,ids,hosts,on,m,.633)
    assert not repeated_bound(hosts,ids,active,on,off,m,.633)[1]
    assert repeated_bound(hosts,ids+[5],active,on+[.80],off+[.9],m+[62],.9)[1]==[ids]
    out=json.loads((HERE/'results.json').read_bytes())
    assert all(ps.digest(HERE/name)==h for name,h in out['files'].items())
    assert all(ps.digest(ROOT/name)==h for name,h in out['sources'].items())
    assert ps.digest(ROOT/'pretrain/round038/answer38.py')==out['reference']
    c=out['totals']
    assert c['windows']==16122 and c['isolated']==77
    assert c['isolated']==c['settled']+c['early']+c['released']
    assert c['settled']==out['summary']['all_single']['n']+out['summary']['all_repeated']['n']==36
    assert all(out['summary'][f'{name}_repeated']['n']==0 for name in ('004','005'))
    assert not out['fit'] and not out['summary']['all_settled']['chord']
    assert all(not all(v.values()) for v in out['gates'].values())
    for d in out['diagnostic'].values():
        assert d['modes']['fixed']['both']==d['n']>d['modes']['pooled']['both']
    print('Isolated, competing, repeated, release, support and report checks passed.')


if __name__=='__main__':
    check()

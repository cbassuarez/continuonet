"""Adversarial timing checks and support of a proposed earlier attack. No per-case exports."""
from collections import Counter
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import measure,fit,seam54

def tests():
    def probe(*contacts,stop=450,bass=450):
        r=measure.movements(sorted([(p,t*1000,e*1000) for p,t,e in contacts],key=lambda v:v[1]),
            40,42,-800000,stop*1000,bass*1000)
        return r['groups']
    a=(60,-120,-37)
    b=(60,62,290)
    assert not probe((60,-120,290))
    assert not probe((60,-120,60),b)
    assert not probe(a,b,stop=61)
    assert probe(a,b)['exposed']['lead']==99000
    assert 'quick' not in probe((60,-600,-37),b)
    pair=probe(a,b,(67,-200,290),(64,50,290))
    assert pair['exposed']['at']['support'] and pair['exposed']['at']['other_carry']
    assert not probe(a,b,(67,-200,290),(64,50,290),bass=70)['exposed']['at']['support']
    cluster=probe(a,b,(64,-120,-40),(64,63,290))
    assert 'together' in cluster and 'exposed' not in cluster
    motion=probe((60,-200,-120),(62,-105,15),(60,35,250))
    assert motion['before']['gap']==155000 and motion['neighbor']['lead']==20000
    back=probe((60,-150,-10),(62,20,130),(60,115,220))
    assert back['after']['lead']==30000 and back['after']['finish']==115000
    assert 'neighbor' not in probe((60,-200,-120),(62,-105,15),(60,35,250),(61,-300,200))
    ambiguity=probe((60,-150,-10),(62,20,130),(60,115,220),(68,23,230))
    assert 'neighbor' not in ambiguity and 'loose' in ambiguity
    assert 'neighbor' not in probe((60,-300,-190),(62,-165,-90),(60,-77,100))
    return 13

def panel(rows):
    taken=[r['groups']['exposed'] for r in rows]
    return dict(n=len(rows),sites=len({r['site'] for r in rows}),
        musician_counts=sorted(Counter(r['m'] for r in rows).values()),onset_quartiles=measure.quant([v['start'] for v in taken]),
        prior_80_to_160ms=sum(-160000<=v['start']<=-80000 for v in taken),
        also_neighbor=sum('neighbor' in r['groups'] for r in rows),
        same_neighbor_pair=sum('neighbor' in r['groups'] and r['groups']['exposed']['order']==r['groups']['neighbor']['order'] for r in rows),
        same_key_release_before_bass=measure.quant([v['gap']-v['offset'] for v in taken]),
        support=sum(v['at']['support'] for v in taken))

def main():
    n=tests()
    rows,totals=measure.read()
    for item in rows:
        for k,v in item['groups'].items():
            assert v['start']<0<=v['offset']<=v['finish']<=450000 and v['after_header']>=0 and v['gap']>=8000
        assert ('quick' in item['groups'])==('exposed' in item['groups'] or 'together' in item['groups'])
        assert ('neighbor' in item['groups'])==('before' in item['groups'] or 'after' in item['groups'])
    assert sum(totals[k] for k in ('no_following_interval','bar','inside','terminal'))==totals['source_intervals']
    rows=[r for r in rows if r['seam']=='bar' and r['change'] and 'exposed' in r['groups']]
    train=[r for r in rows if r['w']<=3]
    assert fit.fit(train)==seam54.CELLS
    assert sum(m for m,a,b in seam54.CELLS)==1
    data=json.loads((D/'timing.json').read_bytes())
    assert fit.summary(train)==data['train']
    for w in (4,5):
        assert fit.score([r for r in rows if r['w']==w],seam54.CELLS)==data['held'][str(w)]['scores']['bar']
    result=dict(training=panel(train),held=panel([r for r in rows if r['w']>=4]),all=panel(rows),
      synthetic_checks=n,measure_sha=measure.digest(D/'measure.py'),fit_sha=measure.digest(D/'fit.py'),
      portable_sha=measure.digest(D/'seam54.py'))
    (D/'checks.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result)
if __name__=='__main__':main()

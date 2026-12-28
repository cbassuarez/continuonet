"""Summarize a bank of paired R165 results, without loading the player."""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from itertools import permutations
from statistics import mean

for name in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
from bank import FAMILIES,bank

D=Path(__file__).resolve().parent
def effective(y):
    _,cnt=np.unique(y,return_counts=True)
    p=cnt/cnt.sum()
    return float(np.exp(-(p*np.log(p)).sum()))

def fingerprints(row):
    return (row['stock'],row['zero'])

def paired(block):
    values = [row for row in block if all('refusal' not in x for x in fingerprints(row))]
    n=len(values)
    result=dict(requests=len(block),joint=n,
           stock_only=sum('refusal' not in r['stock'] and 'refusal' in r['zero'] for r in block),
           zero_only=sum('refusal' in r['stock'] and 'refusal' not in r['zero'] for r in block),
           both_refused=sum('refusal' in r['stock'] and 'refusal' in r['zero'] for r in block))
    if not n:return result
    def changed(field): return sum(r['stock'][field]!=r['zero'][field] for r in values)
    def delta(row):return row['stock']['reward'][0]-row['zero']['reward'][0]
    def stats(arm):
        rows=[r[arm] for r in values]
        ids=[y for r in rows for y in r['observed']]
        return dict(keys=sum(r['keys'] for r in rows), events=len(ids),
          logged_id_mismatches=sum(r['observed_mismatches'] for r in rows),
          reward=np.mean([r['reward'] for r in rows],axis=0).tolist(),
          logged_total=mean(r['logged_reward'][0] for r in rows),
          mean_effective=mean(r['effective'] for r in rows),pooled_effective=effective(ids))
    result.update(stock=stats('stock'),zero=stats('zero'),mean_delta=mean(map(delta,values)),
       changed={field:changed(field) for field in ('midi','notes','actions','pitches','attacks','releases',
            'pitchCounts','clock','fingers','registration','observed','proposals','bass')},
       same_midi=n-changed('midi'),
       proposals_changed_same_midi=sum(s['proposals']!=z['proposals'] and s['midi']==z['midi']
                                        for s,z in map(fingerprints,values)),
       exact_key_events_added=sum(r['added'] for r in values),
       exact_key_events_removed=sum(r['removed'] for r in values),
       higher=sum(delta(r)>1e-12 for r in values),lower=sum(delta(r)<-1e-12 for r in values),
       tied=sum(abs(delta(r))<=1e-12 for r in values))
    return result

def report(doc):
    rows=doc['rows']
    assert [(r['family'],r['request']) for r in rows]==list(bank())
    assert hashlib.sha256(json.dumps(list(bank()),sort_keys=True).encode()).hexdigest()==doc['bank_sha256']
    assert len({r['request']['seed'] for r in rows})==len(rows)==72
    for r in rows:
        assert r['copy_exact']
        if 'added' in r:
            s,z=fingerprints(r)
            assert (r['added']-r['removed'])==s['keys']-z['keys']
            assert (s['notes']==z['notes'])==(r['added']==r['removed']==0)
            for rec in (s,z):
                assert abs(effective(rec['observed'])-rec['effective'])<1e-10
                assert abs(sum(a*b for a,b in zip(rec['reward'][1:],[.18,.19,.23,.40],strict=True))-rec['reward'][0])<1e-12
    families={}
    for family,*_ in FAMILIES:
        subset=[r for r in rows if r['family']==family]
        assert {tuple(r['order']) for r in subset}==set(permutations(('stock','copy','zero')))
        families[family]=paired(subset)
    common=[f for f in families.values() if f['joint']]
    deltas=[f['mean_delta'] for f in common]
    rng=np.random.default_rng(637204)
    boot=rng.choice(deltas,(20000,len(deltas)),replace=True).mean(axis=1)
    overall=paired(rows)
    ratios={k:overall['stock'][k]/overall['zero'][k] for k in ('pooled_effective','mean_effective')}
    return dict(checkpoint=doc['checkpoint'],bank_sha256=doc['bank_sha256'],
        order=['total','form','one','seq','pace'],no_op_exact=len(rows),overall=overall,
        mean_family_delta=mean(deltas),family_bootstrap95=np.quantile(boot,[.025,.975]).tolist(),
        effective_ratios=ratios,families=families)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=D/'observations.json')
    p.add_argument('--out',type=Path,default=D/'summary.json')
    args=p.parse_args()
    result=report(json.loads(args.input.read_bytes()))
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='families'},indent=2))
    for name,fam in result['families'].items():
        print(name,fam['joint'],round(fam.get('mean_delta',0),6),fam.get('same_midi'))

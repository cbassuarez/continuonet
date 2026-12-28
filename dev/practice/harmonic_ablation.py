"""Separate the choice to change harmony from the choice of a fresh key.

CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 .venv/bin/python -IB dev/practice/harmonic_ablation.py
"""
from contextlib import nullcontext
from itertools import groupby
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_audit import request, LOCAL, load
from speaking_test import inspect, preview
from speaking_controls import ring

SEEDS=(71111,71107,71128,42017,19261,73243,84191,90733,26131,80819,95581,37391)
AMOUNTS=(.25,.5,.75,1)


def circuits(upper,ms):
    # A chord interrupts the run. Keep sequential rolls at the finer threshold.
    groups=[]
    for n in upper:
        if not groups or (n['on']-groups[-1][0]['on'])*1000>=ms:groups.append([])
        groups[-1].append(n)
    keys=[g[0]['m'] if len(g)==1 else None for g in groups]
    windows=[]
    for j in range(len(keys)-5):
        x=keys[j:j+6]
        if None in x or len(set(x[:3]))!=3:continue
        windows.append((x[:3]==x[3:],x[0]<x[1]<x[2]))
    return dict(chances=len(windows),twice=sum(m for m,_ in windows),
                rising=sum(m and up for m,up in windows))


def describe(r):
    upper=r['upper']
    w=r['window']
    grips=[list(k) for k,_ in groupby(tuple(s['grip']) for s in r['slots'])]
    return dict(midi=r['sha256'],seed=r['played'],grips=grips,
                contacts=r['verified'],bass=[[x['tick'],x['m']] for x in r['left'] if x['tick']<19200],
                life=ring(upper,0.,r['bass'][5]),
                openings=[[x['tick'],x['m']] for x in upper if x['tick']<3840],
                singles=circuits(upper,60),rolls=circuits(upper,1),
                **{k:w[k] for k in ('attacks','supported','outside','turns','longestAttackGap')})


def main():
    assert __debug__ and preview.WRITTEN
    spec=request()
    api,meta=load(None)
    rows=[]
    for seed in SEEDS:
        for level in AMOUNTS:
            row=dict(seed=seed,level=level)
            for label in ('same','moving'):
                context=patch.object(api['pedal_improv'],'propose',return_value=None) if label=='same' else nullcontext()
                with context:
                    r=inspect(api,'pedal',dict(spec,seed=seed,florid=level))
                row[label]=describe(r)
                assert r['played']==seed
            assert row['same']['bass']==row['moving']['bass']
            rows.append(row)
        print(seed,flush=True)
    dest=LOCAL/meta['session'][:12]/'harmonic-ablation.json'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(dict(**meta,rows=rows),indent=1)+'\n')
    for label in ('same','moving'):
        for level in AMOUNTS:
            co=[row[label] for row in rows if row['level']==level]
            print(label,level,len(co),sum(len(r['grips'])>1 for r in co),
                  {m:[sum(r[m][k] for r in co) for k in ('twice','rising','chances')] for m in ('singles','rolls')},
                  'outside',sum(r['outside']for r in co),'onsets',sum(r['attacks'] for r in co))
    print(dest)


if __name__=='__main__':main()

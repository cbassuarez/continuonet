"""Regenerate supported R022 joins with the original anchors, no raw output."""
import os
for setting in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[setting]='1'
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MOVEMENT=ROOT/'pretrain/round022/movement'
OUT=ROOT/'local/round024/join'
sys.path[:0]=[str(MOVEMENT),str(ROOT/'local/round024/player-1aad0e02855e')]
import extract22, movement22 as m
import join24
assert m.FEATURES==join24.move.FEATURES


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False,sort_keys=True)+'\n')


def data(source,name):
    fit=json.loads((MOVEMENT/'fit.json').read_bytes())
    if name=='test':
        meta=json.loads((MOVEMENT/'results.json').read_bytes())['test_source']
    else:
        meta=fit['source'][name]
    assert all(digest(ROOT/k)==v for k,v in meta['dependencies'].items())
    assert extract22.EXPECTED==meta['archive_sha256']
    path=extract22.OUT/(name+'.npz')
    assert digest(path)==meta['sha256']
    with np.load(path,allow_pickle=False) as f:
        old=dict(f)
    rows=[]
    used=Counter()
    skipped=Counter()
    alignment=Counter()
    outcomes=Counter()
    splits=defaultdict(Counter)
    for t,((work,player,take),take_rows,links) in enumerate(extract22.observations(source,name)):
        assert (work,player,take)==(old['work'][t],old['player'][t],old['take'][t])
        alignment[links]+=1
        for i,x,h,actual,why in take_rows:
            k=t,i-1
            assert np.array_equal(h,old['older'][k])
            if actual is None:
                assert old['y'][k]==-1
                skipped[why]+=1
                continue
            assert m.CLASSES[old['y'][k]]==actual['choice'] and old['y'][k]>=0
            assert np.array_equal(x,old['x'][k]) and actual['accent']==old['accent'][k]
            used[actual['choice']]+=1
            observed=join24.describe(actual)
            label=observed['joint']
            outcomes[label]+=1
            splits[links][label]+=1
            if label=='near':
                continue
            # Order thin, full, thin_breath, full_breath.
            y=join24.CLASSES.index(label)-1
            assert (y%2==0)==(len(actual['after'])<3) and (y>=2)==(actual['gap_ms']>=45)
            rows.append(dict(work=work,player=player,take=take,aligned=links=='annotated',
                             x=x,y=y,gap=actual['gap_ms'],accent=actual['accent']))
    assert used==meta['outcomes'] and skipped==meta['excluded']
    assert sum(used.values())==int((old['y']>=0).sum())
    stats=dict(archive=extract22.EXPECTED,comparison=meta['sha256'],alignment=alignment,
               excluded=skipped,original=used,joint=outcomes,by_alignment=splits,far=len(rows))
    return {k:np.array([r[k] for r in rows]) for k in rows[0]},stats


def filter_rows(d,index):
    return {k:v[index] for k,v in d.items()}


def weight(d):
    weights=np.zeros(len(d['y']))
    players=np.unique(d['player'])
    for p in players:
        works=np.unique(d['work'][d['player']==p])
        for w in works:
            group=(d['player']==p)&(d['work']==w)
            takes=np.unique(d['take'][group])
            for t in takes:
                index=group&(d['take']==t)
                weights[index]=1/(len(players)*len(works)*len(takes)*index.sum())
    assert np.isclose(weights.sum(),1.)
    return weights


def support(d):
    return dict(players=len(set(d['player'])),player_works=len(set(zip(d['player'],d['work']))),
                takes=len(set(zip(d['player'],d['work'],d['take']))),targets=len(d['y']),
                effective_rows=float(1/(weight(d)**2).sum()))

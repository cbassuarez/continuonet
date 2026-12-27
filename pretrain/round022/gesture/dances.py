"""Two separate tests of title evidence. Never conflate attacks with written signs."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median, mean
import itertools
import json
import math
import re
import sys
import numpy as np
from gesture22 import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'pretrain/microrhythm'))
from ornament_scan import peaks
SCORES = ROOT/'local/rhythm/micro-05/score/rows.jsonl'
SCAN = ROOT/'local/micro-data/scan-sources.json'
SCORE_HASH = '9ba3b0b051e939e5c7225137582ab90f05891cb0c59cb335f86cbfe26619aa8a'
SCAN_HASH = '40159efe5a7ca3386e957ff8ab45576276612e2411d64e853bc277972798de70'
TITLES = {'chaconne':r'chacon|ciaccon|ciacon', 'passacaille':r'passaca|passaga', 'sicilienne':r'sicili|sicigl'}
EXCLUDE = {'i15_fr18':'multi-movement', 'i15_fr20':'multi-movement',
           'i15_fr24':'multi-movement', 'i15_fr25':'multi-movement',
           'i15_fr21':'variation collection, segment boundaries unknown',
           'm15_proosdij-baricades_15':'explicitly offers either name',
           'm15_proosdij-chambon_30':'same performer and title as 29, work identity uncertain'}


def title_labels(name):
    return [k for k,v in TITLES.items() if re.search(v,name,re.I)]


def signs():
    """Equal duration thirds within the actual measure. Folded repeats, one row per chord."""
    assert digest(SCORES.read_bytes()) == SCORE_HASH
    raw=defaultdict(lambda:np.zeros((3,2),dtype=int))
    matched=defaultdict(lambda:defaultdict(lambda:np.zeros(2,dtype=int)))
    genres=defaultdict(set)
    kind=defaultdict(Counter)
    signatures=defaultdict(Counter)
    with SCORES.open() as f:
        for line in f:
            x=json.loads(line)
            name=x['name']
            labels=title_labels(name)
            if len(labels)!=1:
                continue
            third=math.floor(3*(x['beat']%x['meter_q'])/x['meter_q'])
            raw[name][third,int(x['code']!='plain')]+=1
            length=round(x['d']/x['meter_q'],8)
            matched[name][third,length][int(x['code']!='plain')]+=1
            genres[labels[0]].add(name)
            kind[name][x['code']]+=1
            signatures[name][x['timesig']]+=1
    assert sorted(map(len,genres.values())) == [2,2]
    def risk(train,test):
        rates = (train+.5) / (train.sum(axis=1,keepdims=True)+1)
        return float(-(test*np.log(rates)).sum()/test.sum())
    contrasts=[]
    for a,b in itertools.product(*[sorted(v) for v in genres.values()]):
        for genre,keys in genres.items():
            test,=keys & {a,b}
            train,=keys - {a,b}
            other,=set(raw)-{a,b,train}
            contrast=dict(genre=genre,test=test,train=train,other=other,
                          same=risk(raw[train],raw[test]),other_loss=risk(raw[other],raw[test]),
                          pooled=risk(raw[train]+raw[other],raw[test]))
            contrasts.append(contrast)
    # Diagnostic, after seeing the primary result. Restrict to strata occurring in every movement,
    # weighting by the smallest number of opportunities. No upsampling sparse cells.
    shared=set.intersection(*(set(v) for v in matched.values()))
    ordered=sorted(shared)
    support=np.array([min(matched[name][k].sum() for name in raw) for k in ordered])
    def controlled(train,test):
        counts=np.array([sum(matched[name][k] for name in train) for k in ordered])
        probs=(counts+.5)/(counts.sum(axis=1,keepdims=True)+1)
        held=np.array([matched[test][k] for k in ordered])
        return float(-((held/held.sum(axis=1,keepdims=True)*np.log(probs)).sum(axis=1)@support)/sum(support))
    for fold in contrasts:
        t,a,b=fold['test'],fold['train'],fold['other']
        fold['matched_same']=controlled([a],t)
        fold['matched_other']=controlled([b],t)
        fold['matched_pool']=controlled([a,b],t)
    return dict(source=SCORE_HASH, counts={k:v.tolist() for k,v in raw.items()}, meters=signatures,
                matched_support=dict(cells=ordered, minimum=support.tolist(), common_per_movement=int(sum(support))),
                signs=kind, folds=contrasts, means={k:mean(c[k] for c in contrasts)
                for k in ('same','other_loss','pooled','matched_same','matched_other','matched_pool')})


def observe(track,source):
    path=ROOT / 'local/work' / source['scan']
    assert digest(path.read_bytes())==source['scan_sha256']
    raw=json.loads(path.read_bytes())
    assert raw['sha256']==source['sha256']
    if source['group']=='magna':
        path=ROOT / 'local/micro-data/scan-cache' / (track+'.json')
        assert digest(path.read_bytes())==source['regenerated_sha256']
        record=json.loads(path.read_bytes())
        assert record['signature']['sha256']==source['sha256']
        events=record['events']
    else:
        events=list(peaks(raw['events']))
    onset=[]
    for t,_,_,_ in events:
        if not onset or t-onset[-1]>.05:
            onset.append(t)
    counts=np.diff(onset)
    center=float(np.median(counts))
    gaps=counts/center
    # Robust to absolute tempo and track duration. These remain detector intervals.
    features=[float((gaps < .66).mean()), float((gaps > 1.5).mean()),
              float((np.abs(np.log2(gaps[1:]/gaps[:-1]))>.75).mean()),
              float(np.median(abs(np.log2(gaps))))]
    return dict(groups=len(onset),median_gap=center,rhythm=features,hash=digest(path.read_bytes()))


def compare(rows, field):
    """Simple nearest-centroid, no fitted recording threshold or test normalization."""
    def vector(row):
        return np.atleast_1d(row[field])
    train=defaultdict(lambda:defaultdict(list))
    tests={}
    for track,row in rows.items():
        if row['split']=='train':
            train[row['style']][row['player']].append(vector(row))
        else:
            tests[track]=row
    centers={g:np.mean([np.mean(v,axis=0) for v in players.values()],axis=0)
             for g,players in train.items()}
    assert set(centers)=={'chaconne','passacaille'}
    artists=set().union(*(set(d) for d in train.values()))
    results={}
    for track,row in tests.items():
        assert row['player'] not in artists
        dist={g:float(np.linalg.norm(vector(row)-mu)) for g,mu in centers.items()}
        results[track]=dict(expected=row['style'],predicted=min(dist,key=dist.get),
                            split=row['split'],distances=dist)
    return results


def recordings():
    assert digest(SCAN.read_bytes())==SCAN_HASH
    x=json.loads(SCAN.read_bytes())
    rows={}
    exclusions={}
    for track,src in x.items():
        labels=title_labels(src['work'])
        if not labels:
            continue
        if track in EXCLUDE:
            exclusions[track]=dict(reason=EXCLUDE[track],title=src['work'])
            continue
        assert len(labels)==1
        rows[track]=dict(style=labels[0],**{k:src.get(k) for k in
                            ('player','work','split','sha256','license','url')},**observe(track,src))
    assert set(exclusions)==set(EXCLUDE)
    # Post hoc sensitivity: restrict both training classes to the same performer.
    artists={v['player'] for v in rows.values() if v['split']=='train'}
    paired={p for p in artists if len({v['style'] for v in rows.values() if v['player']==p})>1}
    matched={k:v for k,v in rows.items() if v['split']!='train' or v['player'] in paired}
    assert len(paired)==1
    return dict(source=SCAN_HASH, tracks=rows, excluded=exclusions,
                matched_artists=sorted(paired), matched=compare(matched,'rhythm'),
                normalized=compare(rows,'rhythm'), clock=compare(rows,'median_gap'))


def main():
    score=signs()
    audio=recordings()
    print('Couperin',score['means'])
    print('Recordings',Counter((r['style'],r['split']) for r in audio['tracks'].values()))
    for k in ('normalized','clock','matched'):
        print(k,Counter((r['split'],r['expected'],r['predicted']) for r in audio[k].values()))
    report=dict(automatic=False,score=score,audio=audio,
                reason='No matched performance corpus covering all three titles. Meter confounded in Couperin.')
    (HERE/'dances.json').write_text(json.dumps(report,indent=1,sort_keys=True,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

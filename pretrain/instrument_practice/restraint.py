"""Does restraint describe every sign? See RESTRAINT.md for the fixed contrasts."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import exp, log
from pathlib import Path
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fit_time import RESERVE, SCORE, fit
from opportunity import features

CODES=('marked','short_trill','other_marks')

def labels(r):
    code=r['code']
    return [int(code!='plain'),int(code=='short_trill'),int(code not in ('plain','short_trill'))]

def feature(r):
    x=features(r['d'],.75*r['d'],r['beat'],r['timesig'])
    x[-1]=0.
    return x

def context(r):
    _,down,pulse,_,_=feature(r)
    return r['timesig'],r['d'],down,pulse

def counts(rows):
    return dict(n=len(rows),**{k:sum(labels(r)[i] for r in rows) for i,k in enumerate(CODES)})

def evaluate(rows,w,i):
    ys=[labels(r)[i] for r in rows]
    ps=[1/(1+exp(-sum(a*b for a,b in zip(w,feature(r),strict=True)))) for r in rows]
    def nll(scale):
        return round(mean(-log(scale*p if y else 1-scale*p) for y,p in zip(ys,ps,strict=True)),6)
    return dict(observed=sum(ys),predicted=round(sum(ps),3),full=nll(1.),quarter=nll(.25))

def comparison(train,targets):
    by_cell=defaultdict(lambda:defaultdict(list))
    for r in train:
        by_cell[context(r)][r['group'],r['name']].append(labels(r))
    def match(r):
        cell=by_cell.get(context(r),{})
        if len(cell)<3 or len({group for group,name in cell})<2:
            return None
        return [mean(mean(y[i] for y in part) for part in cell.values()) for i in range(3)]
    out={}
    for name in targets:
        pairs=[(r,v) for r in targets[name] if (v:=match(r)) is not None]
        out[name]=dict(**counts([r for r,v in pairs]),expected={
            k:round(sum(v[i] for r,v in pairs),3) for i,k in enumerate(CODES)})
    return out

def run():
    targets=defaultdict(list)
    rows=[]
    for r in map(json.loads,SCORE.open()):
        if r['tie_uncertain'] or r['beat']>=r['meter_q'] or r['code']=='other':
            continue
        if r['name'].endswith(('_siciliene','_badinage')):
            targets[r['name']].append(r)
        rows.append(r)
    assert len(targets)==3
    excluded=RESERVE | {r['group'] for part in targets.values() for r in part}
    train=[r for r in rows if r['group'] not in excluded]
    training=[(r['group'],r['name'],feature(r),*labels(r)) for r in train]
    models={k:fit(training,range(4),target=i+3) for i,k in enumerate(CODES)}
    matched=comparison(train,targets)
    trials={}
    for name,part in sorted(targets.items()):
        trials[name]=dict(meters=dict(Counter(r['timesig'] for r in part)),
            lengths={f'{d:g}':counts([r for r in part if r['d']==d]) for d in sorted({r['d'] for r in part})},
            totals=counts(part),long=counts([r for r in part if r['d']>=1.5]),
            clear=counts([r for r in part if not r['tied_in'] and not any(r['tie_times'])]),
            matched=matched[name],
            loss={k:evaluate(part,models[k],i) for i,k in enumerate(CODES)})
    return dict(source=sha256(SCORE.read_bytes()).hexdigest(),excluded=sorted(excluded),n=len(training),
                titles=len({r[1] for r in training}),models=models,scores=trials)

if __name__=='__main__':
    result=run()
    (HERE/'restraint.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['titles'],result['n'])
    for name,t in result['scores'].items():
        print(name,t['meters'],t['totals'],t['long'],t['clear'])
        print(t['matched'],t['loss'])

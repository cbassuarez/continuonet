"""Post-panel robustness and implementation tests for the blocked score comparison."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from statistics import mean
import json
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate as ev
from catalog import bank,OUT
from diagnostic import estimate
import numpy as np


def subset(rows,group):
    return [x for key,x in rows.items() if key.startswith('BWV') and family(key)!=group]


def family(key):
    n=int(key[3:])
    return 'english' if n<812 else 'french' if n<=817 else 'partita'


def families(rows):
    report={}
    for group in ('english','french','partita'):
        test=[x for k,x in rows.items() if k.startswith('BWV') and family(k)==group]
        predictor=ev.fit(subset(rows,group))
        measurements=[ev.scores(case,predictor) for case in test]
        report[group]=dict(n=len(test),means={k:{metric:mean(row[k][metric] for row in measurements)
                            for metric in ('loss','brier')} for k in ev.ARMS})
    return report


def matched(rows):
    """Equal weight within common cells of written beat, prior onset bin and anchor size."""
    eligible={}
    report={}
    for key,x in rows.items():
        strata=defaultdict(lambda:[[],[]])
        for arm,examples in enumerate(x['rows']):
            for beat,prior,coheads,y in examples:
                strata[beat,prior,coheads][arm].append(y)
        cells=defaultdict(list)
        support=[0,0]
        for (beat,_,_),ab in strata.items():
            if all(ab):
                a,b=ab
                cells[beat].append(Fraction(sum(a),len(a))-Fraction(sum(b),len(b)))
                support[beat]+=min(len(a),len(b))
        effect=None
        if min(support)>0:
            difference=mean(cells[1])-mean(cells[0])
            eligible[key]=dict(effect=difference)
            effect=float(difference)
        report[key]=dict(cells=[len(cells[0]),len(cells[1])],paired_mass=support,effect=effect)
    return dict(bach=ev.paired(eligible,True),corrette=ev.paired(eligible,False),suites=report)


def check_api(report):
    errors=[]
    examples={}
    for count in (None,1,4,7):
        for multiple in (False,True):
            for title,t in [('sarabande',1),('minuet',-1)]:
                for beat in (1,2):
                    b=2*beat-3
                    x=[1,b,count==1,count==4,count==7,multiple,t,t*b]
                    expected=1/(1+np.exp(-np.dot(x,report['forecast']['fitted']['interaction'])))
                    q=estimate(title,beat,count,multiple=multiple)
                    errors.append(abs(q-expected))
                    if count==4 and not multiple:
                        examples.setdefault(title,[]).append(q)
    assert max(errors)<1e-14 and len(errors)==32
    for title,b,n,sig in [('sicilienne',1,1,'3/4'),('minuet',0,1,'3/4'),('minuet',1,-1,'3/4'),
                           ('minuet',1,1,'3/2'),('sarabande',3,None,'3/4')]:
        try:
            estimate(title,b,n,meter=sig)
        except ValueError:
            continue
        raise AssertionError('out-of-scope prediction')
    return dict(valid=len(errors),declined=5,one_key_after_four=examples)


def main():
    assert __debug__
    data=json.loads((OUT/'anchors.json').read_bytes())
    rows,summary=ev.panel(data)
    prior=json.loads((HERE/'results.json').read_bytes())
    assert prior['suites']==summary
    single=json.loads((OUT/'anchors.json').read_bytes())
    for item in single.values():
        for bar in item['bars']:
            bar['rows']=[r for r in bar['rows'] if not r[2]]
    out=dict(held_family=families(rows),matched=matched(rows),single=ev.assess(single)[0],
             controls=sha256((HERE/'CONTROLS.md').read_bytes()).hexdigest(),api=check_api(prior))
    bank.write(HERE/'checks.json',out)
    print(out['matched']['bach'],out['matched']['corrette'],out['single']['bach'])
    print(out['api'])


if __name__=='__main__':
    main()

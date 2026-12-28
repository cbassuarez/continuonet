"""One bounded release calibration. See EXCHANGE.md for the fixed decision."""
from collections import defaultdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STORE = ROOT / 'local/instrument_practice/low_fifth'
sys.path.insert(0,str(HERE))
import exchange_levels as levels

TRAIN = [(375,750,1500),(750,1500,3000),(1500,3000,5000)]
TEST = [(750,1125,1500),(1500,2250,3000)]
TIMES = range(0,levels.TAIL+1,levels.STEP)


def calibrated(raw):
    def point(m,d,t):
        source = raw[m][str(d)]
        i = (t-50)//25
        assert source['ms'][i] == t
        return round(100*max(-80,source['dB'][i]))
    return {m:dict({str(d):[point(m,d,d+t) for t in TIMES] for d in levels.REFERENCE},
                   down=[point(m,5000,t) for t in range(50,4951,25)]) for m in raw}


def rows(raw, table, families, triples):
    for name, notes in families.items():
        for m in notes:
            key = table[m]
            for t in TIMES:
                for lo,d,hi in triples:
                    v = raw[m][str(d)]
                    i = (d+t-50)//25
                    assert v['ms'][i]==d+t
                    target = max(-80,v['dB'][i])
                    linear,power,x = levels.release(key,d,t,lo,hi)
                    estimates = dict(linear=linear,power=10*math.log10(power),
                                     exponential=levels.held(key,d)-20*t/(150*math.log(10)))
                    yield name,m,d,t,1/len(notes),x,estimates,target


def fit(data, adapt=False, shuffle=False):
    X = np.array([r[5] for r in data])
    w = np.array([r[4]*(1+int(adapt and r[3]<=175)) for r in data])
    w /= w.sum()
    target = [r[7] for r in data]
    if shuffle:
        rng = random.Random(731012)
        for i in range(0,len(data),3):
            assert len({(r[1],r[3]) for r in data[i:i+3]})==1
            chunk = target[i:i+3]
            rng.shuffle(chunk)
            target[i:i+3] = chunk
    y = np.array(target) - np.array([r[6]['linear'] for r in data])
    penalty = np.eye(X.shape[1])*.001
    return np.linalg.solve((X.T*w)@X+penalty,(X.T*w)@y).tolist()


def evaluate(test, table, weights):
    errors = defaultdict(list)
    for name,m,d,t,w,x,estimates,target in test:
        for method,beta in weights.items():
            estimates[method] = levels.predict(table[m],d,t,beta)
        for method,y in estimates.items():
            for region in ['all','early'] if t<=175 else ['all']:
                errors[d,region,method,name].append(abs(max(-80,min(0,y))-target))
    summary = {}
    for _,d,_ in TEST:
        summary[d] = {}
        for region in ('all','early'):
            stats = summary[d][region] = {}
            for method in ('linear','power','exponential',*weights):
                by_source = {k[3]:float(np.mean(vals)) for k,vals in errors.items()
                             if k[:3]==(d,region,method)}
                stats[method] = dict(mae=float(np.mean(list(by_source.values()))),sources=by_source)
    return summary


def run():
    raw_bytes = (STORE/'keys.json').read_bytes()
    meta = json.loads((STORE/'keys_audit.json').read_bytes())
    assert sha256(raw_bytes).hexdigest()==meta['keysSHA256']
    assert meta['session'].startswith('cb08837e124b')
    assert (meta['sr'],meta['hopMs'],meta['windowMs'],meta['startCenterMs'])==(44100,25,100,50)
    site = Path(os.environ.get('CONTINUONET_SITE', ROOT.parent/'cbassuarez.github.io'))
    bank = (site/'public/labs/continuonet/instrument.json').read_bytes()
    assert sha256(bank).hexdigest()==meta['files']['instrument.json']
    families = defaultdict(list)
    releases = {}
    raw = json.loads(raw_bytes)['keys']
    for m,entry in json.loads(bank)['keys'].items():
        family = entry['harpsichord'][0]
        assert releases.setdefault(family,entry['release'][0])==entry['release'][0]
        for d,p in meta['verification'][m].items():
            assert [s['name'] for s in p['sources']]==[family,entry['release'][0]]
            assert len(p['sends'])==5
        families[family].append(m)
    assert len(families)==len(set(releases.values()))==25 and len(raw)==51
    reserve = sorted(families)[4::5]
    table = calibrated(raw)
    data = list(rows(raw,table,{n:v for n,v in families.items() if n not in reserve},TRAIN))
    weights = dict(pretrain=fit(data),tuned=fit(data,True),shuffle=fit(data,True,True))
    test = list(rows(raw,table,{n:families[n] for n in reserve},TEST))
    scores = evaluate(test,table,weights)
    def delta(region):
        return float(np.mean([s[region]['tuned']['mae']-s[region]['pretrain']['mae']
                              for s in scores.values()]))
    checks = dict(early=delta('early')<0,overall=delta('all')<=0)
    for d,stats in scores.items():
        checks[d] = all(stats['all']['tuned']['mae']<stats['all'][other]['mae']
                        for other in ['linear','power','exponential','shuffle'])
        print(d,{r:{k:round(v['mae'],4) for k,v in s.items()} for r,s in stats.items()})
    choice = 'tuned' if all(checks.values()) else 'linear'
    export = dict(method=choice,beta=weights.get(choice,[]),keys=table,
                  sources={p:h for p,h in meta['files'].items() if p!='script.js'})
    payload = json.dumps(export,sort_keys=True,separators=(',',':'))+'\n'
    (HERE/'exchange_levels.json').write_text(payload)
    report = dict(keys=meta['keysSHA256'],samples=families,releases=releases,heldOut=reserve,fitRows=len(data),
                  testRows=len(test),weights=weights,results=scores,decision=choice,checks=checks,
                  calibration=sha256(payload.encode()).hexdigest())
    (STORE/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(choice,checks,report['calibration'])


if __name__=='__main__':
    run()

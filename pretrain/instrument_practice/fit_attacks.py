"""Compare a pair of sounding attacks with an upper-voice gap and a return. Offline only."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from itertools import pairwise
import json
from math import exp, log
from pathlib import Path
from random import Random
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_time import RESERVE, SCORE
from meter_profile import contexts, forecast
from opportunity import pulse

BASE = HERE/'rhythm.json'
SEED = 42017
EPS = 1e-7


@dataclass(frozen=True)
class Case:
    group: str
    title: str
    action: str
    relation: str
    context: tuple
    reachable_start: bool
    third: bool
    return_third: bool
    dotted: int


def clear(r):
    return not (r['tie_uncertain'] or r['tied_in'] or any(r['tie_times']))


def current_table(rows):
    """Mirror fit_meter.pairs exactly on a specified training split. Check against the mounted file."""
    lines = defaultdict(list)
    for r in rows:
        if r['beat'] < r['meter_q']:
            lines[r['group'],r['name'],r['voice'],r['segment'],r['mc']].append(r)
    counts = defaultdict(lambda:[0, 0])
    for line in lines.values():
        for a,b in pairwise(sorted(line, key=lambda r:r['t'])):
            if abs(a['t']+a['d']-b['t']) > EPS or not (clear(a) and clear(b)):
                continue
            width = a['d']+b['d']
            if width in (.5, 1, 2) and a['d']/width in (.5, .75):
                for key in contexts(a['name'], a['timesig'], a['beat'], width):
                    counts[key][int(a['d'] > b['d'])] += 1
    return dict(counts)


def extract(rows):
    def valid(r):
        return (clear(r) and r['d'] > 0 and -EPS <= r['beat']
                and r['beat']+r['d'] <= r['meter_q']+EPS
                and max(r['holds']) <= r['d']+EPS)
    lines = defaultdict(list)
    for r in rows:
        lines[tuple(r[k] for k in ('group','name','track','segment','voice','mc','volta'))].append(r)
    for (g,name,*_), line in lines.items():
        line.sort(key=lambda r:r['t'])
        for i,(a,b) in enumerate(pairwise(line)):
            if not valid(a) or not valid(b) or a['timesig'] != b['timesig']:
                continue
            gap = b['t'] - a['t'] - a['d']
            if gap < -EPS or abs(b['beat'] - a['beat'] - a['d'] - gap) > EPS:
                continue
            action = 'gap' if gap > EPS else 'pair'
            if action == 'gap' and (a['after'] or b['grace']):
                continue
            first = gap if action == 'gap' else a['d']
            if abs(first+b['d']-1) > EPS or min(abs(first-.5), abs(first-.75)) > EPS:
                continue
            beat = a['beat'] + (a['d'] if action == 'gap' else 0)
            assert abs(pulse(a['timesig'])-a['beat_unit']) < EPS
            ctx = tuple(contexts('',a['timesig'],beat,1.)[:4])
            same = set(a['keys']) == set(b['keys'])
            third = (action == 'pair' and len(a['keys']) == len(b['keys']) == 1
                     and abs(a['keys'][0]-b['keys'][0]) in (3,4))
            back = False
            if third and i:
                prev = line[i-1]
                back = (valid(prev) and prev['keys'] == b['keys'] and prev['d'] >= .5
                        and abs(prev['t']+prev['d']-a['t']) <= EPS)
            yield Case(g,name,action,'same' if same else 'changed',ctx,
                       beat >= .5-EPS,third,back,int(first > .625))


def odds(p):
    return log(p/(1-p))


def probability(x):
    return 1/(1+exp(-x))


def calibrate(cases, rows):
    """Leave the entire source collection out of each prior probability used to fit the adjustment."""
    prior = {}
    for group in sorted({r.group for r in cases}):
        table = current_table([r for r in rows if r['group'] != group])
        for r in cases:
            if r.group == group:
                prior[r] = odds(forecast(table,r.context,4))
    rng = Random(SEED)
    partitions = defaultdict(list)
    for r in cases:
        partitions[r.title,r.action].append(r)
    bins = defaultdict(list)
    for local in partitions.values():
        tags = [r.relation for r in local]
        rng.shuffle(tags)
        for r, tag in zip(local,tags,strict=True):
            for key in (r.action, r.action+'/'+r.relation, r.action+'/shuffled/'+tag):
                bins[key].append(r)
    model = {}
    for key, local in bins.items():
        titles = Counter(r.title for r in local)
        # Identical rows share an out-of-fold prior. Repetitions still contribute to title mass.
        terms = [(1/titles[r.title],r.dotted,prior[r]) for r in local]
        lo,hi = -12.,12.
        for _ in range(48):
            x = (lo+hi)/2
            gradient = x + sum(w*(probability(logit+x)-y) for w,y,logit in terms)
            if gradient < 0:
                lo = x
            else:
                hi = x
        model[key] = dict(shift=(lo+hi)/2, titles=len(titles),
                          constant=(.5+sum(w*y for w,y,_ in terms))/(1+len(titles)))
    return model


def predict(r, model, table):
    p = forecast(table,r.context,4)
    def adjusted(key):
        return probability(odds(p)+model[key]['shift'])
    action = r.action
    return dict(constant=model[action]['constant'], meter=forecast(table,r.context,2),
                phase=p, action=adjusted(action), split=adjusted(action+'/'+r.relation),
                shuffled=adjusted(action+'/shuffled/'+r.relation))


def categories(r):
    yield r.action
    yield r.action+'/'+r.relation
    if r.reachable_start:
        yield r.action+'/later'
        yield r.action+'/later/'+r.relation
        if r.third:
            yield 'pair/later/third'
        if r.return_third:
            yield 'pair/later/return'


def support(cases):
    return dict(windows=len(cases), titles=len({r.title for r in cases}),
                even=sum(not r.dotted for r in cases), dotted=sum(r.dotted for r in cases),
                groups=[len({r.group for r in cases if r.dotted == y}) for y in (0,1)])


def report(train, held, model, table):
    splits = defaultdict(list)
    for r in train+held:
        for key in categories(r):
            splits[key].append(r)
    result = {}
    for key, rows in sorted(splits.items()):
        training = support([r for r in rows if r.group not in RESERVE])
        test = [r for r in rows if r.group in RESERVE]
        metrics = {}
        for group in sorted({r.group for r in test}):
            local = [r for r in test if r.group == group]
            scores = defaultdict(lambda:defaultdict(list))
            for r in local:
                for k,p in predict(r,model,table).items():
                    assert 0 < p < 1
                    scores[k][r.title].append(-log(p if r.dotted else 1-p))
            loss = {k:mean(mean(vals) for vals in d.values()) for k,d in scores.items()}
            metrics[group] = dict(windows=len(local), dotted=sum(r.dotted for r in local), loss=loss)
        avg = {k:mean(g['loss'][k] for g in metrics.values()) for k in next(iter(metrics.values()))['loss']} if metrics else {}
        wins = sum(g['loss']['split'] < g['loss']['phase'] for g in metrics.values())
        enough = min(training['groups']+support(test)['groups']) >= 3
        clears = (enough and wins*2 > len(metrics)
                  and all(avg['split'] < avg[k] for k in ('constant','action','phase','shuffled')))
        result[key] = dict(train=training, held=support(test), collections=metrics, loss=avg,
                           wins=wins, support_ok=enough, clears=clears)
    return result


def check_contact():
    """Inspect emitted note-on times directly. Neither the classifier nor the trace names the action."""
    import viol_gesture as vg
    result = {}
    for ratio in (.5,.75):
        schedule = (1., 1.+ratio)
        double,info,_ = vg.play(((6,0),(5,0)),0.,2.,lift=schedule)
        upper = [on for key,on,_,_ in double if key==43 and on>=1.]
        assert info['division'] and upper == [schedule[1]]
        single,info,hand = vg.play(((6,0),),0.,2.)
        assert not [on for _,on,_,_ in single if on>=1.]
        receipt = vg.quick_return(single,info,hand,schedule,{5})
        pair = [on for _,on,_,_ in single if on>=1.]
        assert receipt and pair == list(schedule)
        result[str(ratio)] = dict(upper_on=upper,single_on=pair)
    return result


def main():
    train,held = [],[]
    owners = {}
    for r in map(json.loads,SCORE.open()):
        assert r['name'] != '08_huitieme_prelude'
        assert owners.setdefault(r['name'],r['group']) == r['group']
        (held if r['group'] in RESERVE else train).append(r)
    source = sha256(SCORE.read_bytes()).hexdigest()
    incumbent = json.loads(BASE.read_text())
    table = current_table(train)
    assert incumbent['source'] == source and table == incumbent['counts']
    contacts = check_contact()
    examples = list(extract(train))
    model = calibrate(examples,train)
    path = HERE/'attacks.json'
    result = dict(source=source, incumbent=sha256(BASE.read_bytes()).hexdigest(),
                  held_groups=sorted(RESERVE), seed=SEED, model=model, contacts=contacts)
    path.write_text(json.dumps(result,allow_nan=False))
    frozen = json.loads(path.read_text())['model']
    test = list(extract(held))
    assert {r.group for r in test} == RESERVE
    result['evaluation'] = report(examples,test,frozen,table)
    path.write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    for key,r in result['evaluation'].items():
        print(key,r['train']['windows'],r['held']['windows'],r['held']['dotted'],
              {k:round(v,5) for k,v in r['loss'].items()},r['wins'],r['clears'])


if __name__=='__main__':
    main()

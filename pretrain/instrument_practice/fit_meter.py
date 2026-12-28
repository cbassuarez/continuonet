"""Dotted against even, conditional on a pair of attacks. This estimates written rhythm only."""
from collections import Counter, defaultdict
from itertools import pairwise
import hashlib
import json
import math
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_time import SCORE, RESERVE
from meter_profile import contexts, forecast


def pairs():
    events = defaultdict(list)
    for r in map(json.loads, SCORE.open()):
        if r['beat'] < r['meter_q']:
            events[r['group'],r['name'],r['voice'],r['segment'],r['mc']].append(r)
    for (group,name,*_),line in events.items():
        for a,b in pairwise(sorted(line,key=lambda r:r['t'])):
            if abs(a['t']+a['d']-b['t']) > 1.e-7 or any(r['tie_uncertain'] or r['tied_in']
                      or any(r['tie_times']) for r in [a,b]):
                continue
            width = a['d']+b['d']
            if width not in (.5,1,2) or a['d']/width not in (.5,.75):
                continue
            yield group,name,contexts(name,a['timesig'],a['beat'],width),int(a['d']>b['d'])


def main():
    data=list(pairs())
    table=defaultdict(lambda:[0,0])
    titles=defaultdict(set)
    for g,name,ctx,y in data:
        if g in RESERVE:
            continue
        for k in ctx:
            table[k][y]+=1
            titles[k].add(name)
    held={}
    for g in sorted(RESERVE):
        rows = [r for r in data if r[0]==g]
        loss = {}
        for d in [1,2,4,5]:
            ll = [-math.log(p if y else 1-p) for _,_,ctx,y in rows for p in [forecast(table,ctx,d)]]
            loss[d] = round(sum(ll)/len(ll),6)
        held[g] = dict(pairs=len(rows),loss=loss)
    result=dict(source=hashlib.sha256(SCORE.read_bytes()).hexdigest(),held=held,
                counts=dict(sorted(table.items())),movements={k:len(titles[k]) for k in sorted(titles)})
    (HERE/'rhythm.json').write_text(json.dumps(result,indent=1)+'\n')
    print(held,table['all'])
    for style,meter,beat in [('air','4/4',0),('air','4/4',.5),('sicilienne','6/8',0),('sicilienne','12/8',0),('gigue','6/8',0),('air','2/2',0)]:
        ctx=contexts(style,meter,beat,1.)
        print(style,meter,beat,[(k,table.get(k),len(titles[k])) for k in ctx],forecast(table,ctx))


if __name__=='__main__':
    main()

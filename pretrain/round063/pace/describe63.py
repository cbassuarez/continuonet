"""Lengths and local spread under both clocks, measured separately from any fitted rule."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit63 import records,SPLIT,book
from measure63 import describe
from measure import ROOT
sys.path.remove(str(ROOT))
sys.path.insert(0,str(D.parents[1]/'round062'))
from motion.audit import clock,recover,pan
def quartiles(q):
    return [round(float(x),3) for x in np.percentile(q,[10,25,50,75,90])]
def reference(tag,part):
    # Distributions over qualifying runs, unweighted. Report each clock.
    hist=defaultdict(Counter)
    players=Counter()
    for k,p in records.items():
        if book[k]['part']!=part or tag+'4' not in p:continue
        r=p[tag+'4']
        players[book[k]['player']]+=r['runs']
        for m,counts in r['hist'].items():hist[m].update({int(i):v for i,v in counts.items()})
    assert all(sum(v.values())==sum(players.values())for v in hist.values())
    return dict(runs=sum(players.values()),players=players,ms={k:quartiles(list(v.elements()))for k,v in hist.items()})
def pulses(row):
    ms=clock(row)
    hits={(a,m)for a,b,m,h in pan.keys(row['rows'])if h==2}
    for s,v in zip(row['slots'],row['lines'],strict=True):
        f=v.get('flow54')
        if not f:continue
        times=f['times'];pitches=f['pitches']
        assert all((t,m)in hits for t,m in zip(times,pitches,strict=True))
        yield np.array([ms(a,b)for a,b in zip(times,times[1:])]),np.array(pitches),times
def contour(g,p):
    # Repeated gaps can also arise from quantization of MIDI to ticks.
    vals={k:float(v[0]) for k,v in describe(g[:,None]).items()}
    vals.update(quickest=float(g.min()),slowest=float(g.max()),under90=float((g<90).mean()),
          repeat2=float((abs(g[2:]-g[:-2])<2).mean()),different=int(len(set(p))),
          adjacent=float(np.mean(abs(np.diff(p))<=2)),travel=int(np.ptp(p)),
          changes=int(np.sum(np.diff(p)[1:]*np.diff(p)[:-1]<0)))
    q=np.sign(np.diff(p))
    # A literal period anywhere from three through twelve keys.
    vals['match']=max([float((p[k:]==p[:-k]).mean())for k in range(3,min(13,len(p)//2+1))],default=0.)
    return vals
def heard(rows):
    parts=defaultdict(list)
    for r in rows:
        if not r.get('trace',{}).get('roll'):continue
        mode=r['trace']['roll']['mode']
        for g,p,t in pulses(r):
            if len(g)<5:continue
            v=contour(g,p)
            for k in ('all',mode):parts[k].append(v)
            # Disjoint eight-attack subspans without a change of bass.
            for j in range(0,len(p)-7,8):
                parts['eight'].append(contour(g[j:j+7],p[j:j+8]))
            for j in range(0,len(p)-11,12):
                parts['twelve'].append(contour(g[j:j+11],p[j:j+12]))
    return {k:dict(n=len(vs),metrics={m:quartiles([r[m]for r in vs])for m in vs[0]})for k,vs in parts.items()}
def run():
    data={part:{k:reference(k,part)for k in ('brisk','longFast','motion','movingFast')}for part in SPLIT}
    data.update({panel:heard(recover('062',panel))for panel in ['long','ordinary']})
    return data
if __name__=='__main__':
    a=run()
    (D/'description.json').write_text(json.dumps(a,indent=1)+'\n')
    for key in a:
        for tag,r in a[key].items():
            if key in SPLIT:
                print(key,tag,r['runs'],*(r['ms'][j+'b'][2] for j in ('center','iqr','swing4','local','tenNinety')))
            else:
                print(key,tag,r['n'],*(r['metrics'][j][2]for j in ('center','iqr','swing4','local','tenNinety','match')))

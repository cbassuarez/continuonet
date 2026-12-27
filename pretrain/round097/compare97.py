"""Hold every input except the named dance fixed and compare actual contact schedules."""
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'round095'),str(D.parent/'round092'),str(D.parent/'round090')]
from cross95 import read,cases,path,STYLES,sha
from evidence90 import elapsed
def sound(row):
    # No score labels, category, arm name, or MIDI header enter this comparison.
    t=elapsed(row['tempo'])
    return sorted((t(0,h['tick']),t(0,h['end']),h['pitch'],h['track'])for h in row['hands'])
def compare(a,b):
    x,y=sound(a),sound(b)
    slim=lambda x:[(p,h)for u,v,p,h in x]
    bass=lambda x:[r for r in x if r[-1]==0]
    ticks=lambda p:sorted((r['tick'],r['end'],r['pitch'],r['track'])for r in p['hands']if r['hand']=='L')
    act=lambda p:[(s['i'],s['action'],s['kind'],s['grip'],s['family'])for s in p['segments']]
    unchanged=x==y
    return dict(pairs=1,audibleInput=int(not unchanged),midi=int(a['midi']!=b['midi']),
                tempo=int(a['tempo']!=b['tempo']),bassPlayed=int(bass(x)!=bass(y)),
                lowerTicks=int(ticks(a)!=ticks(b)),gesture=int(act(a)!=act(b)),
                count=int(len(x)!=len(y)),pitch=int(slim(x)!=slim(y)),finger=int(a['hands']!=b['hands']))
def inspect(v):
    data=read(v)
    groups=defaultdict(list)
    for key,cfg in cases():
        groups[cfg['seed']].append((key,cfg,data[key]))
    assert len(groups)==144
    counts=Counter()
    stats=defaultdict(Counter);different=[]
    for seed,g in groups.items():
        assert len(g)==4 and [cfg['style']for k,cfg,p in g]==STYLES
        cfg=g[0][1]
        assert all(dict(r,style=cfg['style'])==cfg for _,r,_ in g)
        meter=cfg['meter'];school=cfg['school']
        counts['requests']+=len(g);counts['sets']+=1
        if any('refused'in p for k,r,p in g):
            counts['incomplete']+=1
            continue
        howmany=len({tuple(sound(p))for k,r,p in g})
        counts['distinct'+str(howmany)]+=1
        for (k,r,p),(l,s,q)in combinations(g,2):
            tag=r['style']+' / '+s['style']
            info=compare(p,q)
            for key in ('all',tag,meter,meter+' '+tag,'school '+school):
                stats[key].update(info)
        if howmany>1:
            different.append(dict(seed=seed,meter=meter,school=school,
                items=[dict(style=r['style'],key=k,sha256=p['midi'],notes=p['n'])for k,r,p in g]))
    return dict(source=sha(Path(__file__)),plan=sha(D/'PLAN.md'),inputs=sha(path(v)),version=v,
        counts=counts,pairs=stats,different=different)
if __name__=='__main__':
    for v in sys.argv[1:]:
        z=inspect(v)
        print(v,z['counts'],z['pairs']['all'])
        (D/('style'+v+'.json')).write_text(json.dumps(z,indent=1)+'\n')

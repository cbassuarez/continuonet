"""Early offers over an existing bass. Matched controls concern the ground, not the melody."""
from collections import defaultdict, Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json,os,sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ensemble as panel
SOURCES=panel.SOURCES


@contextmanager
def anchor(p):
    import grips04,reader
    choose=grips04.choose
    left=defaultdict(list)
    for c in reader.performance(p)['contacts']:
        if c['hand']=='L':
            left[c['slot']].append((c['start'],c['stop'],c['pitch'],'L',c['kind'],True))
    def fixed(p,i,events,quiet):
        return [n for n in choose(p,i,events,quiet) if n[3]!='L']+left[i]
    with patch.object(grips04,'choose',fixed):
        yield


def trio(case,seed):
    import reader
    cfg=panel.options(case,seed)
    base,source=panel.run(cfg)
    out=dict(case=case,seed=seed,source=source)
    if not base:
        return {},out
    players={}
    with anchor(base):
        sham,control=panel.run(cfg)
        assert sham and reader.verified25(sham)==reader.verified25(base)
        out['sham']=control['midi']
        out['matched']={}
        for src in SOURCES:
            p,row=panel.run(panel.options(case,seed,src))
            if p:
                players[src]=p
            out['matched'][src]=row
    if len(players)<3:
        return {},out
    rows=list(out['matched'].values())
    out['held']={key:all(r[key]==source[key] for r in rows)
                 for key in ('left','lf','bass','registration','grips')}
    first=[r['sweeps'][0]['attacks'] if 0 in r['arms']['sweeps'] else [] for r in rows]
    keys=[[(m,t) for t,m in v] for v in first]
    out['first']=first
    out['distinct']=len({tuple(t for m,t in u) for u in keys})==3
    out['same']=all(keys) and len({tuple(sorted(m for m,t in u)) for u in keys})==1
    out['candidate']=out['same'] and out['distinct'] and all(
        out['held'][k] for k in ('left','bass','registration'))
    return players,out


def main(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    results=[]
    count=Counter()
    selected=[]
    for case in ('whole','minor'):
        for seed in range(25121,25133):
            out=trio(case,seed)[1]
            raw=[panel.run(panel.options(case,seed,src))[1] for src in SOURCES]
            out['raw']=raw
            count['raw_refused']+=sum('refused' in v for v in raw)
            count['raw_sweeps']+=sum(len(v.get('sweeps',())) for v in raw)
            results.append(out)
            count['trios']+=1
            count['sham']+=int('sham' in out)
            count['matched_refused']+=sum('refused' in v for v in out.get('matched',{}).values())
            count['matched_sweeps']+=sum(len(v.get('sweeps',())) for v in out.get('matched',{}).values())
            for key in ('same','distinct','candidate'):
                count[key]+=int(out.get(key,False))
            for key,v in out.get('held',{}).items():
                count[key]+=int(v)
            if out.get('candidate'):
                selected.append([case,seed])
            print(case,seed,out.get('candidate'),out.get('held'),flush=True)
    file=panel.OUT/('early-'+player.name+'.json')
    file.write_text(json.dumps(results,indent=1)+'\n')
    info=dict(model=player.name,totals=count,selected=selected,sha256=sha256(file.read_bytes()).hexdigest())
    (HERE/'early.json').write_text(json.dumps(info,indent=1)+'\n')
    print(info)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

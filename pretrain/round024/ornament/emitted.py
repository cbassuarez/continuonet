"""Compare written-motion predictions to committed keyboard contacts in the ledger."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from math import log
from pathlib import Path
from statistics import mean
import json
import os
import sys

import ornament24 as model

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round024/player-dc853f33e869'
sys.path.insert(0,str(HERE.parent/'voices'))
from verify_voices import cases, digest


def trace(contacts,i,rank,a,b,x,y):
    """Do not count a spread first attack as a division. Flag that approximation."""
    name='v'+str(rank)
    start,end=a['start'],a['stop']
    entered=[n for n in contacts if n['start']<b['stop'] and n['stop']>start
             and name in n['line']['voices']]
    entered.sort(key=lambda n:n['start'])
    before=[n for n in entered if n['start']<end]
    after=next((n for n in entered if n['stop']>end),None)
    if not before or not after:
        return 'missing'
    if any(n['line']['status']!='assigned' for n in before+[after]):
        return 'ambiguous'
    if before[0]['pitch']!=x or after['pitch']!=y:
        return 'different-anchor'
    joined=before if before[-1] is after else before+[after]
    if any(u['stop']>v['start'] for u,v in zip(joined,joined[1:])):
        return 'overlap'
    pitches=[n['pitch'] for n in before]+[after['pitch']]
    times=[0]+[n['start']-start for n in before[1:]]+[end-start]
    outcome=model.target(pitches,times,after['start']==end)
    return dict(labels=outcome,spread=bool(before[0]['start']>start or after['start']>end),
                tied=bool(after['start']<end),held=before[0] is after,
                ornament=any('ornament' in n['line']['roles'] for n in before))


def analysis(p,ledger,name,cells,exact,highlights):
    from r022.cadence.policy import predict as incumbent
    slots=ledger['slots']
    contacts=[n for n in ledger['contacts'] if n['hand']=='R']
    counts=Counter()
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        if abs(b['bass']-a['bass']) not in (1,2,5,7):
            counts['unsupported-bass']+=len(a['voicing'])
            continue
        raw=model.contexts(*p['structure'][i:i+2],p['meter'])
        base=incumbent(raw)
        moves=[]
        mark=name in ('major','minor') and i==2
        for rank,proposal in enumerate(raw):
            counts['candidates']+=1
            r=trace(contacts,i,rank,a,b,*proposal[2:4])
            if isinstance(r,str):
                counts[r]+=1
                continue
            probs=model.predict(proposal)
            counts.update(dict(observed=1,spread=int(r['spread']),held=int(r['held']),
                               active=r['labels'][0],ornament=int(r['ornament']),
                               active_without_tag=int(r['labels'][0] and not r['ornament']),
                               tagged_direct=int(not r['labels'][0] and r['ornament'])))
            q=float(1-base[rank,0])
            moves.append((rank,proposal,r,q))
            for label,actual in zip(model.HEADS[:-1],r['labels'],strict=True):
                if actual is None:
                    continue
                for dst in [cells] if r['spread'] else [cells,exact]:
                    dst[label].append((probs[label],actual))
                    if label=='active':
                        dst['r022'].append((q,actual))
            if mark:
                highlights.setdefault(name,[]).append(dict(rank=rank,observed=r,
                    probabilities={k:round(v,6) for k,v in probs.items()},r022=round(q,6)))
        for (j,f,u,q),(k,s,v,h) in combinations(moves,2):
            if u['labels'][0]==v['labels'][0]:
                continue
            probs=model.choose(f,s)
            other=model.independent(q,h)
            for dst in [cells] if u['spread'] or v['spread'] else [cells,exact]:
                dst['voice'].append((probs,u['labels'][0]))
                dst['independent'].append((other,u['labels'][0]))
            if mark:
                highlights[name].append(dict(pair=[j,k],first_active=u['labels'][0],
                    trained=round(probs,6),independent=round(other,6)))
    return counts


def summarize(cells):
    return {k:dict(n=len(v),actual=sum(y for _,y in v),
                   mean_p=round(mean(p for p,y in v),6),
                   ties=sum(p==.5 for p,y in v),
                   disagreements=sum((p-.5)*(2*y-1)<0 for p,y in v),
                   nats=round(mean(-log(p if y else 1-p) for p,y in v),6))
            for k,v in cells.items()}


def main():
    manifest=json.loads((PLAYER/'r024/manifest.json').read_text())
    assert manifest['sha256']=='dc853f33e86977c0591b82008b74d4767253c825f414116b08361fc4c8aafd8b'
    for k,v in manifest['files'].items():
        assert digest(PLAYER/k)==v
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    prior=json.loads((HERE.parent/'voices/checks.json').read_text())['cases']
    output=dict(player=manifest['sha256'],cases={},approaches={})
    all_rows,strict=defaultdict(list),defaultdict(list)
    unique,seen=defaultdict(list),set()
    total=Counter()
    for group,name,cfg,_ in cases():
        record=output['cases'][name]=dict(group=group)
        try:
            p=reader.round024(**cfg)
        except reader.NoReading as exc:
            record['rejected']=[r.get('reason') for r in exc.args[1]]
            continue
        midi=reader.verified24(p)
        ledger=reader.performance(p)
        assert ledger['midi']==sha256(midi).hexdigest()
        record.update(midi=ledger['midi'],matches_previous_panel=ledger['midi']==prior[name].get('midi'))
        sample=defaultdict(list)
        counts=analysis(p,ledger,name,sample,strict,output['approaches'])
        for k,rows in sample.items():
            all_rows[k].extend(rows)
            if ledger['midi'] not in seen:
                unique[k].extend(rows)
        seen.add(ledger['midi'])
        assert midi==reader.verified24(p)
        record['counts']=counts
        total.update(counts)
    output.update(counts=total,including_spread=summarize(all_rows),exact=summarize(strict),
                  unique_midi=len(seen),one_per_digest=summarize(unique))
    print(total)
    print(output['including_spread'])
    (HERE/'emitted.json').write_text(json.dumps(output,indent=1,sort_keys=True,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

"""Can a change of finger alone clear a tight new grip with all other assignments fixed?"""
from itertools import permutations
import keyaudit,legacy06,substitution15
from r024.physical import physical24


def test(p,event):
    decoded=keyaudit.decode(legacy06.encode(p))
    posture=physical24.analyze(p,decoded,clauses=(event,))
    j=posture['joins'][event-1]
    contacts=[n for n in posture['contacts'] if n['track']==2 and n['event']==event]
    if not 2<=len(contacts)<=3 or any(n['transfer'] for n in contacts):
        return
    starts={(n['tick'],n['pitch']) for n in contacts}
    rows=p['fingering']['assignments']
    ids=[k for k,r in enumerate(rows) if r['track']==2 and (r['tick'],r['pitch']) in starts]
    assert len(ids)==len(contacts)
    attempts=0
    margins=[]
    next_margins=[b['R']['min_margin_ms'] for b in posture['joins'][event:]]
    for option in permutations(range(1,6),len(ids)):
        trial=rows.copy()
        for k,f in zip(ids,option,strict=True):
            trial[k]=dict(rows[k],finger=f)
        attempts+=1
        if not substitution15.verify(*decoded,trial):
            continue
        alt=physical24.analyze(dict(p,fingering=dict(p['fingering'],assignments=trial)),decoded,clauses=(event,))
        if any(m is not None and z['R']['min_margin_ms'] is not None and z['R']['min_margin_ms']<min(m,10)
               for z,m in zip(alt['joins'][event:],next_margins,strict=True)):
            continue
        margin=alt['joins'][event-1]['R']['min_margin_ms']
        margins.append((margin if margin is not None else 1.e6,option))
    top=max(margins)
    return dict(trials=attempts,valid=len(margins),prior=[rows[k]['finger'] for k in ids],best=top,
                sufficient=top[0]>=10+j['R']['min_margin_ms'])

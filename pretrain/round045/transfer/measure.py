"""Reconstruct activity only from verified physical contacts, plus explicitly separate action labels."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read45 import HERE,DATA,LOCAL,ARCHIVES,FROZEN,PINS,sha,fp,jobs,encode
import audit,collateral,compare

BASIC={'place','spread','resolution'}
KEYS=('right','nonbasic','outside','offgrip','middle','moves','turns','moving_slots','turn_slots','marked_slots')
ROLES=('body','approach','arrival','finish')


def parts(d,j):
    if j in d['approaches']:return 'approach'
    if j-1 in d['approaches']:return 'arrival'
    if j>d['approaches'][-1]+1:return 'finish'
    return 'body'


def measure(p,d,j):
    s=p['structure'][j]
    assert s['event']==j and not s['part']
    lo,hi=round(s['t']*960),round((s['t']+s['d'])*960)
    attacks=[(a,b,m,k) for i,a,b,m,k in p['actions'] if lo<=a<hi]
    keys=[(r['tick'],r['end'],r['pitch']) for r in p['rows'] if r['track']==2 and lo<=r['tick']<hi]
    assert sorted(keys)==sorted((a,b,m) for a,b,m,k in attacks)
    keys_by_pitch={(m,a):b for a,b,m in keys}
    assert len(keys_by_pitch)==len(keys)
    ranks=p['lines'][j].get('strikes',[]) if j<len(p['lines']) else []
    assigned=Counter((m,a) for rank in ranks for m,a,b in rank)
    qualified={k for k,c in assigned.items() if c==1 and k in keys_by_pitch}
    flags=Counter(untagged=len(keys)-len(qualified),
                  invalid=sum(c for k,c in assigned.items() if k not in qualified),
                  wrong_slot=sum(i!=j for i,a,b,m,kind in p['actions'] if lo<=a<hi))
    motion=[]
    turns=[]
    for r,rank in enumerate(ranks):
        def linked(u,v):
            x,a,_=u
            y,b,_=v
            return (x!=y and (x,a) in qualified and (y,b) in qualified and a<b and keys_by_pitch[x,a]<=b)
        for u,v in zip(rank,rank[1:]):
            if linked(u,v):motion.append((r,u[0],v[0],u[1],v[1]))
        for u,v,w in zip(rank,rank[1:],rank[2:]):
            if linked(u,v) and linked(v,w) and u[0]==w[0] and 1<=abs(u[0]-v[0])<=2:
                turns.append((r,u[0],v[0],u[1],v[1],w[1]))
    kinds=Counter(k for a,b,m,k in attacks)
    nonbasic=sum(k not in BASIC for a,b,m,k in attacks)
    dur=audit.length(p['tempo'],lo,hi)
    middle=sum(max(145,dur/5)<=audit.length(p['tempo'],lo,a)<.8*dur for a,b,m,k in attacks)
    counts=dict(right=len(keys),nonbasic=nonbasic,outside=sum(m%12 not in s['pcs'] for a,b,m in keys),
            offgrip=sum(m not in s['voicing'] for a,b,m in keys),middle=middle,moves=len(motion),turns=len(turns),
            moving_slots=int(bool(motion)),turn_slots=int(bool(turns)),marked_slots=int(bool(nonbasic)))
    return dict(slot=j,role=parts(d,j),counts=counts,kinds=kinds,flags=flags,
                moved=motion,turn=turns,upper=sorted(keys))


def add(rows):
    return {k:sum(r['counts'][k] for r in rows) for k in KEYS}


def harmonic(p,design):
    return [a for a in sorted(collateral.marks(p)) if a[1]-1 in design['approaches']]


def inspect(item,p):
    idx,c,d=item
    assert p['index']==idx
    cfg=c['cfg']
    r=dict(index=idx,design=c['design'],degree=c['degree'],instrument=cfg['instrument'],passes=cfg['passes'],
           ending='terminal' if d['terminal'] else 'before_tonic',status=p['status'],ok=False,joins=[],marks=[],outgoing=[],slots=[])
    if p['status']!='played':
        r['reason']=p.get('reason',p.get('error'))
        return r
    assert fp(p['rows'])==p['fingers']
    js=[audit.join(c,d,p,i) for i in d['approaches']]
    js[-1]['role']=r['ending']
    known=p['recognized']==d['approaches']
    native=p['complete'] is True
    ok=native and known and all(j['ok'] for j in js)
    played=sorted(collateral.marks(p))
    slots=[measure(p,d,i) for i in range(d['positions'])]
    counts=add(slots)
    assert counts['right']==len(p['actions'])
    end=p['structure'][-1]
    t=round(end['t']*960)+round(end['d']*960)//5
    actual={v['pitch'] for v in p['rows'] if v['track']==2 and v['tick']<=t<v['end']}
    r.update(known=known,native=native,ok=ok,joins=js,midi=p['midi'],
             clean=not p['parallels'] and not p['unprepared'] and not p['physical']['missing']
             and not p['physical']['unresolved_exact'],
             transfers=sum('transfer' in v for v in p['rows']),
             marks=played,outgoing=harmonic(p,d),slots=slots,right=counts['right'],counts=counts,
             end_missing=sorted(set(end['voicing'])-actual))
    return r


def read(player):
    raw=(DATA/(player.name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['frozen']==FROZEN and doc['driver']==sha((HERE/'read45.py').read_bytes())
    assert doc['archive']==sha(player.with_suffix('.zip').read_bytes())
    if player.parent.name!='round045':assert ARCHIVES[str(player.relative_to(LOCAL))]==doc['archive']
    rows=[inspect(item,p) for item,p in zip(jobs(),doc['results'],strict=True)]
    return rows,doc['results'],dict(player=player.name,archive=doc['archive'],capture=sha(raw),
           driver=doc['driver'],frozen=FROZEN,dependencies=PINS,method=sha(Path(__file__).read_bytes()))


def summary(rows):
    result=audit.totals(rows)
    js=[j for r in rows for j in r['joins']]
    ss=[s for r in rows for s in r['slots']]
    result.update(issues_by_index=[dict(index=r['index'],slot=j['slot'],issues=j['issues'],native=j['native'])
                                    for r in rows for j in r['joins'] if not j['ok']],
                  failures={r['index']:r['reason'] for r in rows if 'reason' in r},
                  motions=Counter(m[0] for r in rows for m in r['marks']),
                  outgoing=sum(len(r['outgoing']) for r in rows),
                  terminal_probe={r['index']:r['end_missing'] for r in rows if r.get('end_missing')},
                  by_role={role:dict(joins=len(group),correct=sum(j['ok'] for j in group),
                            supported=sum(j['ms80'] for j in group))
                           for role in ('repeat','before_tonic','terminal') if (group:=[j for j in js if j['role']==role])},
                  whole_at_80ms=sum(r['ok'] and all(j['ms80'] for j in r['joins']) for r in rows),
                  transfers=sum(r.get('transfers',0) for r in rows),slots=len(ss),
                  counts=add(ss),kinds=dict(sum((s['kinds'] for s in ss),Counter())),
                  flags={k:sum(s['flags'][k] for s in ss) for k in ('untagged','invalid','wrong_slot')},
                  categories={role:add([s for s in ss if s['role']==role]) for role in ROLES})
    return result


def report(player):
    rows,parts,pin=read(player)
    result=dict(pins=pin,totals=summary(rows))
    (DATA/(player.name+'-slots.json')).write_bytes(encode(rows))
    (DATA/(player.name+'-summary.json')).write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':
    if len(sys.argv)>1:report(Path(sys.argv[1]).resolve())
    else:
        for rel in ARCHIVES:report(LOCAL/rel)

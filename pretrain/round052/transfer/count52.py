"""Count rising triads in the entire baseline. Audit actual, not requested, contacts."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read52 import BASE,ZIP,HERE,LOCAL,DATA,check,sha,encode,fp,FROZEN,jobs
sys.path.insert(0,str(HERE.parents[1]/'round048/transfer'))
from test48 import evidence
import audit


def records(name=BASE,pin=ZIP):
    raw=(DATA/(Path(name).name+'.json')).read_bytes()
    src=json.loads(raw)
    assert src['archive']==pin and src['frozen']==FROZEN and src['driver']==sha((HERE/'read52.py').read_bytes())
    assert len(src['records'])==len(jobs())
    return src['records'],sha(raw)


def observed(p,d,i):
    lo,hi,bass=d['bounds'][i]
    ms=lambda t:audit.length(p['tempo'],lo,t)
    duration=ms(hi)
    hits=sorted((ms(r['tick']),r['pitch'],ms(r['end'])) for r in p['rows']
            if r['track']==2 and lo<=r['tick']<hi and r['pitch']>=max(48,bass+3)
            and ms(r['tick'])<=min(240,duration-61))
    if len(hits)!=3:return None
    t,keys,ends=zip(*hits)
    if len(set(keys))!=3 or max(keys)-min(keys)>12 or min(ends)<t[-1]+32:return None
    gaps=[t[1]-t[0],t[2]-t[1]]
    kind=('compact' if sum(gaps)<48 else 'irregular' if min(gaps)<8 else
        'up' if keys[0]<keys[1]<keys[2] else 'down' if keys[0]>keys[1]>keys[2] else 'irregular')
    return dict(kind=kind,gaps=gaps,keys=keys,offsets=t,overlap=min(ends)-t[-1])


def classify(i,j,d,p):
    row=dict(index=i,design=int(j['design']),instrument=j['cfg']['instrument'],seed=j['cfg']['seed'],
             degree=j['degree'],status=p['status'],control=j['control'])
    if 'rows' not in p:return dict(row,error=p.get('reason'))
    metrics,marks,joins=evidence(p,j,d)
    assert len(p['grouped'])==len(d['bounds'])
    events=[]
    for k,g in enumerate(p['grouped']):
        x=observed(p,d,k)
        assert g['event']==k and (g['shape'][0] if g['shape'] else None)==(x['kind'] if x else None)
        if not x:continue
        why=g['reason'] or ('protected' if not g['unblocked'] else 'short' if g['duration']<.45 else None)
        events.append(dict(event=k,group=g['group'],free=g['free'],eligible=not why,blocked=why,**x))
    return dict(row,midi=p['midi'],metrics=metrics,events=events,measured=len(p['grouped']),judge=p['judge'],
         errors=[a for a in joins if not a['ok']],marks_failed=marks['misses'],bind_errors=marks['unkept'])


def count(rows):
    ok=[r for r in rows if 'events' in r]
    hits=[r for x in ok for r in x['events']]
    up=[r for r in hits if r['kind']=='up']
    courses=[r['metrics'] for r in ok]
    return dict(jobs=len(rows),played=len(ok),positions=sum(r['measured'] for r in ok),shapes=Counter(r['kind'] for r in hits),
          up_stops=Counter(r['blocked'] or 'eligible' for r in up),up_free=sum(r['free'] for r in up),up_group=sum(r['group'] for r in up),
          eligible=Counter(r['kind'] for r in hits if r['eligible']),
          up_jobs=sum(any(r['kind']=='up' for r in x['events']) for x in ok),
          up_candidate_jobs=sum(any(r['kind']=='up' and r['eligible'] for r in x['events']) for x in ok),
          **{k:sum(c[k] for c in courses) for k in ('physical','judge','opportunities','held','complete','support80','marks','losses','binds','unkept')})


def count_all(name=BASE,pin=ZIP):
    source,digest=records(name,pin)
    details=[]
    explicit=[]
    for (i,j,d),r in zip(jobs(),source,strict=True):
        assert i==r['index']
        details.append(classify(i,j,d,r['plain']))
        if r['control']:explicit.append(classify(i,j,d,r['control']))
    eligible=[dict(index=x['index'],design=x['design'],seed=x['seed'],**r)
              for x in details if x['instrument']=='harpsichord' for r in x.get('events',[]) if r['kind']=='up' and r['eligible']]
    totals={k:count([x for x in details if x['instrument']==k]) for k in ('harpsichord','organ')}
    print(name,totals)
    print('eligible',[(x['index'],x['event']) for x in eligible])
    controls={k:Counter(x['status'] for x in explicit if x['control']==k) for k in ('rise','even','off')}
    print('controls',controls)
    summary=dict(archive=pin,capture=digest,counts=totals,eligible_harpsichord=eligible,controls=controls,
         failures=[r for r in details+explicit if 'events' not in r or r['errors'] or r['judge']!='accepted'])
    (DATA/(Path(name).name+'-events.json')).write_bytes(encode(dict(readings=details,controls=explicit)))
    (HERE/(Path(name).name+'-counts.json')).write_text(json.dumps(summary,indent=1)+'\n')
    return summary


if __name__=='__main__':count_all(*sys.argv[1:])

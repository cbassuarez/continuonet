"""Compare actual attacks in the two archives under the same clock for each changed request."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from statistics import median
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from round036 import replay as batch
from round036.replay import replay

def listen(task):
    import reader,keyaudit,record
    job,arm=task
    item=job['item']
    p=reader.chains(**item['cfg'])
    raw=reader.verified34(p)
    assert replay.hash_bytes(raw)==job['expected'][arm]['midi']
    ns,tempo,ppq=keyaudit.decode(raw)
    notes=sorted((x,u,m) for x,u,m,h in ns if h==2)
    played={(round(v['on']*ppq),round(v['end']*ppq),v['m']):v['kind']
            for v in p['actions'] if v['hand']=='R'}
    assert sorted(played)==notes
    sec=record.clock(p)[1]
    targets={}
    for j in job['expected']['base']['joins']:
        for k,role in enumerate(('prior','approach','arrival')):
            i=j['slot']+k-1
            assert i not in targets
            targets[i]=role,bool(j['errors'])
    slots=[]
    for i,s in enumerate(p['structure']):
        role,fault=targets.get(i,('other',None))
        t,u=round(ppq*s['t']),round(ppq*(s['t']+s['d']))
        strikes=[v for v in notes if t<=v[0]<u]
        marked=[v for v in strikes if played[v] not in {'place','spread','resolution'}]
        outside=[v for v in strikes if v[2]%12 not in s['pcs']]
        row=dict(role=role,fault=fault,attacks=len(strikes),marked=len(marked),active=int(bool(marked)),outside=len(outside))
        if role=='arrival':
            times=[max(t,a) for a,b,k in notes if k%12==s['degrees'][3] and b>t and a<u]
            row['delay']=round(1000*(sec(min(times)/ppq)-sec(t/ppq)),3) if times else None
        slots.append(row)
    assert sum(v['attacks'] for v in slots)==len(notes)
    return dict(clock=replay.digest(tempo),slots=slots)

def pairs(player,arm,jobs):
    with ProcessPoolExecutor(max_workers=1,initializer=batch.init,initargs=(player,)) as pool:
        return list(pool.map(listen,[(j,arm) for j in jobs]))

def summary(rows):
    totals={}
    for role in ('prior','approach','arrival','other'):
        local=[r for r in rows if r['base']['role']==role]
        if not local:continue
        arms={}
        for side in ('base','earlier'):
            values=[r[side] for r in local]
            d=arms[side]=dict(slots=len(local),**{k:sum(r[k] for r in values) for k in ('attacks','marked','active','outside')})
            if role=='arrival':
                delays=[r['delay'] for r in values if r['delay'] is not None]
                d.update(absent=len(local)-len(delays),median_ms=median(delays) if delays else None,
                         above_200ms=sum(v>200 for v in delays),carried_or_on_time=delays.count(0))
        delta=Counter()
        for r in local:delta[r['request']]+=r['earlier']['marked']-r['base']['marked']
        arms['direction']=dict(more=sum(x>0 for x in delta.values()),less=sum(x<0 for x in delta.values()),
                                equal=sum(x==0 for x in delta.values()))
        totals[role]=arms
    return totals

def main(player):
    jobs=[r for r in batch.cases() if r['expected'].get('earlier',{}).get('selected')]
    assert len(jobs)==45
    before=pairs(batch.PLAYER,'base',jobs)
    after=pairs(player,'earlier',jobs)
    rows=[]
    for i,(job,b,e) in enumerate(zip(jobs,before,after,strict=True)):
        assert b['clock']==e['clock']
        q=job['item']
        for slot,(x,y) in enumerate(zip(b['slots'],e['slots'],strict=True)):
            assert (x['role'],x['fault'])==(y['role'],y['fault'])
            rows.append(dict(request=i,index=job['index'],panel=job['group'],line=q['design'],slot=slot,
                instrument=q['cfg']['instrument'],degree=q['degree'],base=x,earlier=y))
    by={group:{z:summary([r for r in rows if r[group]==z]) for z in sorted({r[group] for r in rows})}
        for group in ('panel','line','instrument','degree')}
    report=dict(overall=summary(rows),by=by,affected=summary([r for r in rows if r['base']['fault']]),
          already=summary([r for r in rows if r['base']['fault'] is False]),cases=len(jobs),
          measure=replay.file(Path(__file__)),plan=replay.file(HERE/'PLAN.md'),records=replay.digest(rows),
          archives=[replay.file(v.with_suffix('.zip')) for v in (batch.PLAYER,player)])
    (batch.LOCAL/'activity.json').write_text(json.dumps(rows)+'\n')
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')
    print(report['overall'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

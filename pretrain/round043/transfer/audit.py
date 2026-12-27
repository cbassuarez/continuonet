"""Direct pitch, coverage and register evidence for each written approach."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,DATA,FROZEN,REFERENCE,panel,fp,sha

BASE='player-9dbbd899f0ff'


def contact(r):
    return (r['tick'],r['end'],r['pitch'],r['track'])


def time(tempo,k):
    return sum((min(k,tempo[i+1][0] if i+1<len(tempo) else k)-x)*y
               for i,(x,y) in enumerate(tempo) if x<k)


def length(tempo,t,u):
    return (time(tempo,u)-time(tempo,t))/960000


def grip(tempo,keys,held,lo,hi,bass,chord):
    """Longest continuous sounding interval of this chord with its bass and crossing contact."""
    if not held:return 0
    a,b=max(lo,held['tick']),min(hi,held['end'])
    spans=[(a,b)]
    for m,h in [(bass,0)]+[(x,2) for x in chord]:
        spans=[(max(t,x),min(z,y)) for t,z in spans for x,y,k,s in keys
               if s==h and m==k and min(z,y)>max(t,x)]
    return max((length(tempo,t,z) for t,z in spans),default=0)


def join(job,design,rec,i):
    root=design['root']
    third=4 if job['degree']=='V' else 3
    a,b=rec['structure'][i:i+2]
    assert a['degrees']=={'7':root,'6':(root+10)%12,'3':(root+5)%12}
    assert b['degrees']=={'8':root,'5':(root+7)%12,'3':(root+third)%12}
    assert a['b']==b['b']+1 and b['b']%12==root
    lo,t,hi=(round(x*960) for x in (a['t'],b['t'],b['t']+b['d']))
    u,v=a['voicing'],b['voicing']
    assert len(u)==len(v)==3 and sorted(u)==u and sorted(v)==v
    delta={0:0,5:third-5,10:-3}
    dst=[m+delta[(m-root)%12] for m in u]
    fixed,=[m for m in u if m%12==root]
    keys=[contact(r) for r in rec['rows'] if r['tick']<hi and r['end']>lo]
    held=next((r for r in rec['rows'] if r['track']==2 and r['pitch']==fixed and r['tick']<t<r['end']),None)
    def coverage(note,x,y):
        return sum(max(0,min(z,y)-max(x,s)) for s,z,m,h in keys if m==note and h==2)
    faults=[]
    if v!=dst:faults.append('ranks')
    if not held:faults.append('tie')
    if not all(any(h==0 and s==k and m==bass for s,z,m,h in keys)
               for k,bass in ((lo,a['b']),(t,b['b']))):faults.append('bass')
    probe=t+(hi-t)//5
    heard={(m-root)%12 for s,z,m,h in keys if h==2 and s<=probe<z}
    if third not in heard or 7-third in heard:faults.append('third')
    if any(5*coverage(m,lo,t)<t-lo or 5*coverage(n,t,hi)<hi-t
            for m,n in zip(u,dst,strict=True) if m!=fixed):faults.append('coverage')
    native=rec['by_join'].get(str(i),'missing')
    ok=not faults and native is True
    overlap=[grip(rec['tempo'],keys,held,x,y,bass,chord)
             for x,y,bass,chord in ((lo,t,a['b'],u),(t,hi,b['b'],dst))]
    return dict(slot=i,role='finish' if i==design['approaches'][-1] else 'repeat',
                start=lo,join=t,stop=hi,issues=faults,native=native,ok=ok,root=fixed,held=held,
                overlap=overlap,ms80=ok and min(overlap)>=80,source=u,destination=v)


def read(stem):
    jobs=panel()
    path=DATA/(stem+'.json')
    doc=json.loads(path.read_bytes())
    if stem==BASE:assert doc['archive']==REFERENCE
    assert doc['frozen']==FROZEN and doc['method']==sha((HERE/'capture.py').read_bytes())
    inspected=[]
    for (k,c,d),rec in zip(jobs,doc['results'],strict=True):
        assert k==rec['index'] and rec['status']!='error'
        out=dict(index=k,design=c['design'],degree=c['degree'],instrument=c['cfg']['instrument'],
                 passes=c['cfg']['passes'],status=rec['status'],ok=False,joins=[])
        if rec['status']=='played':
            assert rec['fingers']==fp(rec['rows'])
            js=[join(c,d,rec,i) for i in d['approaches']]
            known=rec['recognized']==d['approaches']
            native=rec['complete'] is True
            ok=native and known and all(r['ok'] for r in js)
            out.update(joins=js,ok=ok,known=known,native=native,
                       clean=not any(rec[t] for t in ('unprepared','parallels'))
                             and not any(rec['physical'][t] for t in ('missing','unresolved_exact')),
                       right=sum(v['track']==2 for v in rec['rows']),midi=rec['midi'])
        else:out['reason']=rec['reason']
        inspected.append(out)
    return inspected,doc['results'],dict(player=stem,archive=doc['archive'],capture=sha(path.read_bytes()),
                         frozen=FROZEN,auditor=sha(Path(__file__).read_bytes()),method=doc['method'])


def totals(rows):
    jobs=[r for r in rows if r['status']=='played']
    js=[x for r in jobs for x in r['joins']]
    return dict(requests=len(rows),played=len(jobs),clean=sum(r['clean'] for r in jobs),
                recognized_all=sum(r['known'] for r in jobs),native=sum(r['native'] for r in jobs),
                whole=sum(r['ok'] for r in jobs),right=sum(r['right'] for r in jobs),
                due=sum(r['passes'] for r in rows),joins=len(js),complete=sum(r['ok'] for r in js),
                native_joins=sum(r['native'] is True for r in js),
                held=sum(bool(r['held']) for r in js),ms80=sum(r['ms80'] for r in js),
                issues=Counter(x for j in js for x in j['issues']),
                declined=[r['index'] for r in rows if r['status']=='declined'],
                incomplete=[r['index'] for r in jobs if not r['ok']])


def report(stem):
    rows,raw,pins=read(stem)
    result=dict(pins=pins,overall=totals(rows),by={str(y):totals([r for r in rows if r[k]==y])
        for k in ('degree','instrument','passes') for y in sorted(set(r[k] for r in rows))})
    (HERE/(stem+'.json')).write_text(json.dumps(result,indent=1)+'\n')
    (DATA/(stem+'-inspect.json')).write_text(json.dumps(rows,sort_keys=True)+'\n')
    print(stem,result['overall'])


if __name__=='__main__':report(Path(sys.argv[1]).name if len(sys.argv)>1 else BASE)

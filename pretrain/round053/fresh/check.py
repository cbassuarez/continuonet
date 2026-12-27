"""Fresh R053 ordinary and one numbered answer per job. No seed replacement."""
from pathlib import Path
import json,sys,hashlib
from collections import Counter
import importlib.util
D=Path(__file__).resolve().parent
helper=D.parent/'cadence/check.py'
spec=importlib.util.spec_from_file_location('exposed',helper)
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
P=c.ROOT/'local/round053/player-6dcb41c88097'
ZIP='1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525'
PIN='1a702ccc20e66daf45fcaa1d59fd4c84e77370e6bcfcbf2823ef68b8b8b782fd'
def at(item,p,doc,raw,i):
    a,b=p['structure'][i-1:i+1]
    assert i==b['event'] and i-1==a['event']
    root={'Cm':7,'Dm':9,'Em':11,'Gm':2,'Am':4,'Bm':6}[item['cfg']['key']]
    third=3 if item['quality']=='v' else 4
    held=item['family']=='763'
    ns,tempo,ppq=raw
    clock=c.keyaudit.clock(tempo)
    t,j,z=map(lambda v:round(ppq*v),(a['t'],b['t'],b['t']+b['d']))
    faults=[]
    def expect(ok,why):
        if not ok:faults.append(why)
    expect(b['b']%12==root and b['degrees'][3]==(root+third)%12,'written fifth')
    expect(a['b']-b['b']==(-2 if item['family']=='rising' else 1),'written approach')
    def grip(k,x,y):
        expect(any(m==k['b'] and h==0 and u==x for u,v,m,h in ns),'bass')
        def exact(u):
            keys=[m for s,e,m,h in ns if h==2 and s<=u<e]
            return sorted(keys)==list(k['voicing']) and any(s<=u<e and h==0 and m==k['b'] for s,e,m,h in ns)
        points=sorted({x,y}|{u for s,e,m,h in ns for u in (s,e) if x<u<y})
        ms=sum(clock(v)-clock(u) for u,v in zip(points,points[1:]) if exact(u))/960000
        return [exact(x+(y-x)//5),round(ms,3)]
    approach=grip(a,t,j)
    landing=grip(b,j,z)
    crossed=[m for s,e,m,h in ns if h==2 and m%12==root and s<j<e]
    heard={(m-root)%12 for s,e,m,h in ns if h==2 and s<=j+(z-j)//5<e}
    expect(third in heard and 7-third not in heard,'arrival third')
    expect(7 in heard and 0 in heard,'early root or fifth')
    if held:
        steps={0:0,5:third-5,10:-3}
        original=a['voicing']
        rotated=[m+steps.get((m-root)%12,200) for m in original]
        expect(list(b['voicing'])==rotated,'direction')
        expect(len(crossed)==1 and crossed[0] in original and crossed[0] in b['voicing'],'sustained pitch')
        def duration(k,x,y):return sum(max(0,min(e,y)-max(s,x)) for s,e,m,h in ns if h==2 and m==k)
        expect(all(5*duration(m,t,j)>=j-t and 5*duration(n,j,z)>=z-j
                   for m,n in zip(original,rotated) if m!=n),'principal coverage')
    def kinds(k):
        return sorted({r['kind'] for r in doc['contacts'] if r['hand']=='R' and r['slot']==k
                       and r['kind'] not in ('place','spread','resolution')})
    return dict(slot=i,faults=faults,approach=approach,landing=landing,crossing=len(crossed),
            approach_activity=kinds(i-1),arrival_activity=kinds(i),
            labels=[r['kind'] for r in doc['events'][i]['cadences']])
def read(item,offer):
    cfg=item['cfg']
    slot=item['slot']
    try:p=c.reader.chains(**cfg,**({'answer':slot} if offer else {}))
    except ValueError as err:
        return None,dict(refusal=str(err)[:350])
    data=c.reader.verified53(p)
    raw=c.keyaudit.decode(data)
    doc=c.reader.performance(p)
    ns,tempo,ppq=raw
    assert doc['midi']==c.sha(data) and doc['primary']==p['key']==cfg['key']
    assert c.keyaudit.scan(*raw)['passed'] and c.substitution15.verify(*raw,p['fingering']['assignments'])
    assert c.mr09.verify(p,raw)==p['mr09']['joined']
    assert sorted((r['start'],r['stop'],r['pitch'],r['track']) for r in doc['contacts'])==ns
    physical=doc['summary']['physical']
    out=dict(midi=c.sha(data),hands=c.ledger24.fingerprint(p['fingering']),missing=physical['missing'],
        unresolved=physical['unresolved_exact'],positions=[at(item,p,doc,raw,i) for i in (slot,2*slot+1)])
    if offer:
        log=p['round024']['answer38']
        out.update(status=log['status'],reference=log['reference'],
                   reasons=[v['reason'] for v in log['screen']+log['attempts'] if 'reason' in v])
        if log['status']=='played':
            route=log['route']
            seq=route['notes']
            out['route']=dict(role=route['role'],at=log['slot'],fingers=route['fingers'],
                in_midi=all((*r,2) in ns for r in seq),
                stepped=seq[0][2]==seq[2][2] and 0<abs(seq[0][2]-seq[1][2])<=2,
                inside=all(round(960*p['structure'][slot]['t'])<=s<e<=round(960*p['structure'][slot+1]['t']) for s,e,m in seq))
    return p,out
def main():
    seal=c.read(D/'seal.json')
    assert seal['panel']==PIN==c.sha((D/'panel.json').read_bytes())
    assert seal['plan']==c.sha((D/'PLAN.md').read_bytes())
    out=c.start(P,53,ZIP)
    out.update(script=c.sha(Path(__file__).read_bytes()),library=c.sha(helper.read_bytes()),panel=PIN,plan=seal['plan'])
    rows=out['jobs']=[]
    for job in c.read(D/'panel.json'):
        p,a=read(job,False)
        q,b=read(job,True)
        row=dict(id=job['id'],ordinary=a,requested=b)
        if p is not None and q is not None:
            d=row['diff']=c.compare(p,q,job['slot'])
            d['reference']=b['reference']==a['midi']
            if b['status']=='declined':
                d['passed']=d['reference'] and a['midi']==b['midi'] and a['hands']==b['hands'] and not d['removed'] and not d['added']
            else:
                route=b['route']
                d['passed']=bool(d['reference'] and d.get('exact') and not d['outside'] and
                  d['same_clock'] and d['same_register'] and d['same_left'] and a['midi']!=b['midi'] and
                  route['at']==job['slot'] and route['inside'] and route['stepped'] and route['in_midi'] and
                  a['positions'][1]==b['positions'][1] and not b['positions'][0]['faults'])
        rows.append(row)
        print(job['id'],a.get('refusal',''),b.get('status',b.get('refusal')),
              str([r['faults'] for r in a.get('positions',[])]),a.get('unresolved'),row.get('diff',{}).get('passed'),flush=True)
    (D/'results.json').write_text(json.dumps(out,indent=1,default=lambda r:r.item())+'\n')
if __name__=='__main__':main()

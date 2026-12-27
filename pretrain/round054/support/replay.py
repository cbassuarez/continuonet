"""Uncommitted R053 support probe on the complete, previously seen ordinary bank."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'arrival')]
import capture as c

def verified(p):
    data=reader.verified53(p)
    raw=s.keyaudit.decode(data)
    ns,tempo,ppq=raw
    assert ppq==960 and s.keyaudit.scan(*raw)['passed']
    assert s.substitution15.verify(*raw,p['fingering']['assignments'])
    assert s.mr09.verify(p,raw)==p['mr09']['joined']
    doc=reader.performance(p)
    assert doc['midi']==sha256(data).hexdigest()
    assert sorted((a['start'],a['stop'],a['pitch'],a['track']) for a in doc['contacts'])==ns
    physical=doc['summary']['physical']
    return raw,doc['midi'],[len(physical['missing']),physical['unresolved_exact']]

def change(p,q,a,b):
    assert a[1:]==b[1:]
    w=q['round024']['support54']
    i,x,y,m,z=[w[k] for k in ('slot','before','after','pitch','end')]
    assert Counter(a[0])-Counter(b[0])==Counter([(x,z,m,2)])
    assert Counter(b[0])-Counter(a[0])==Counter([(y,z,m,2)])
    for rows,key,scale in [(lambda v:v['actions'],'on',960),(lambda v:v['fingering']['assignments'],'tick',1)]:
        amended=[]
        for note in rows(p):
            r=dict(note)
            if r.get('m',r.get('pitch'))==m and r['hand']=='R' and round(r[key]*scale)==x:
                r[key]=y/scale if scale==960 else y
            amended.append(r)
        assert Counter(map(s.ledger24.canonical,amended))==Counter(map(s.ledger24.canonical,rows(q)))
    for field in ('structure','bass','counterpoint','meter','mr09'):
        assert p[field]==q[field],field
    assert s.memory42.observations(p,a)==s.memory42.observations(q,b)
    for j,(old,new) in enumerate(zip(p['trajectory'],q['trajectory'],strict=True)):
        if j==i:
            assert w['prior_observation']=={k:old[k] for k in s.SAVED}
            old=dict(old,**{k:new[k] for k in s.SAVED})
        assert s.ledger24.canonical(old)==s.ledger24.canonical(new)
    assert w['reference']==p['round024']['sha256']
    s.join29.complete(q,s.join29.sevenths(p,None),q['fingering']['assignments'])
    return {k:v for k,v in w.items() if k!='prior_observation'}

def audit(name,cfg,expected):
    p=reader.chains(**cfg)
    a,old,profile=verified(p)
    assert old==expected
    fingerprint=s.ledger24.canonical(p)
    required=s.join29.sevenths(p,None)
    sites=[site[0] for site in s.candidates(p,required)]
    q=s.apply(p)
    assert s.ledger24.canonical(p)==fingerprint
    assert s.apply(q) is q
    if p is q:
        b,new,after=a,old,profile
        changes=None
    else:
        b,new,after=verified(q)
        assert profile==after==[0,0]
        changes=change(p,q,a,b)
    clock=s.keyaudit.clock(a[1])
    def span(v,i):
        windows=s.windows(v['fingering']['assignments'],v['structure'][i])
        return round(max(((clock(y)-clock(x))/960000 for x,y in windows),default=0.),3)
    tests=[[i,span(p,i),span(q,i),span(p,i+1),span(q,i+1)] for i in required]
    assert all(after>=before and first==second for i,before,after,first,second in tests)
    return dict(name=name,old=old,new=new,physical=profile,sites=sites,change=changes,tests=tests)

if __name__=='__main__':
    c.init()
    import reader,support54 as s
    evidence=c.read(c.D/'capture.json')
    log=dict(archive=c.PIN,support=c.digest(D/'support54.py'),test=c.digest(D/'replay.py'),
             baseline=c.digest(c.D/'capture.json'),jobs=[])
    for src in ('prior','fresh'):
        assert c.digest(c.paths[src])==evidence['inputs'][src]
        for i,row in enumerate(c.read(c.paths[src])):
            key=f'{src}-{i}'
            r=audit(key,row['cfg'],evidence['status'][key])
            log['jobs'].append(r)
            print(key,r['sites'],r['change'],flush=True)
    rows=[t for job in log['jobs'] for t in job['tests']]
    log['counts']=dict(jobs=len(log['jobs']),sites=sum(len(r['sites']) for r in log['jobs']),
        changed=sum(bool(r['change']) for r in log['jobs']),slots=len(rows),
        zero_approach=[sum(t[i]==0 for t in rows) for i in [1,2]],
        short_approach=[sum(t[i]<80 for t in rows) for i in [1,2]],
        short_landing=[sum(t[i]<80 for t in rows) for i in [3,4]])
    print(log['counts'])
    (D/'results.json').write_text(json.dumps(log,default=lambda v:v.item(),separators=(',',':'))+'\n')

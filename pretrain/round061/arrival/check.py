"""Plug the trial into the two existing pre-export support hooks on the sealed player."""
from pathlib import Path
import sys,json,gzip,pickle,traceback
from collections import Counter
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readings import *
from copy import deepcopy
def install():
    from r054 import support54
    import arrival61
    native=support54.apply
    def before(p):
        q=native(p)
        return arrival61.apply(q)
    return patch.object(support54,'apply',before)

def coverage(ns,s,t,held,a,b,time):
    start=max(a,held[0]);end=min(b,held[1])
    parts=[n for n in ns if n[0]<end and n[1]>start and n[3]!=1]
    points=sorted({start,end}|{k for t,u,_,_ in parts for k in (t,u) if start<k<end})
    spans=[]
    for i,j in zip(points,points[1:]):
        down=[(m,h) for t,u,m,h in parts if t<=i<u]
        if (s['b'],0) in down and sorted(m for m,h in down if h==2)==list(s['voicing']):
            if spans and spans[-1][1]==i:spans[-1][1]=j
            else:spans.append([i,j])
    return max([0]+[time(y)-time(x) for x,y in spans])

def validate(p,expected):
    import reader,mr09,keyaudit,substitution15
    from r029 import join29
    from r044 import back44
    from r055 import guard55
    raw=reader.verified24(p);ns,tm,ppq=dec=keyaudit.decode(raw)
    time=keyaudit.clock(tm)
    rows=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)==ns
    assert sorted((round(960*n['on']),round(960*n['end']),n['m'],0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])==ns
    assert mr09.verify(p,dec)==p['mr09']['joined']
    doc=reader.performance(p)
    assert doc['midi']==sha(raw)
    assert sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts'])==ns
    roles=doc['summary']['physical']
    assert not roles['missing'] and not roles['unresolved_exact']
    holds=join29.sevenths(p,None)
    faults=[]
    try:join29.complete(p,holds,rows)
    except ValueError as err:faults.append(str(err))
    marks=sorted(back44.motions(p))
    if any(not back44.physical(p,m) for m in marks):faults.append('missing motion')
    prior=[(round(960*s['t']),l['prior'][1]) for s,l in zip(p['structure'],p['voicelines']) if l.get('prior')]
    assert all((a,m) in {(t,k) for t,u,k,h in ns if h==2} for a,m in prior)
    if expected is not None and list(sorted(holds))!=expected:faults.append('missing seventh')
    joins=[]
    for i,rule in sorted(holds.items()):
        s,r=p['structure'][i:i+2]
        a,t,z=[round(960*q) for q in (s['t'],r['t'],r['t']+r['d'])]
        root=r['b']%12
        crossing=[(x,y,m) for x,y,m,h in ns if x<t<y and h==2 and m%12==root and m in s['voicing'] and m in r['voicing']]
        if len(crossing)!=1:faults.append('wrong crossing');continue
        held=crossing[0]
        old=coverage(ns,s,t,(a,z),a,t,time)
        before=coverage(ns,s,t,held,a,t,time);after=coverage(ns,r,t,held,t,z,time)
        assert (before,after)==guard55.coverage(p,i)
        third=(root+(4 if rule['degree']=='V' else 3))%12
        if not any(x<z and y>t and h==2 and m%12==third and m in r['voicing'] for x,y,m,h in ns):
            faults.append('missing third')
        joins.append(dict(i=i,carry=held,quality=rule['degree'],bass=r['b'],prior=round(old/960000,4),
                 before=round(before/960000,4),after=round(after/960000,4),passed=min(before,after)>=80*960000))
    tr=p['round024']
    perf=tr.get('performance54',{})
    return dict(midi=sha(raw),notes=len(ns),checks=faults,joins=joins,
            priors=len(prior),motions=len(marks),wave=bool(perf.get('roll')),ending=bool(perf.get('ending')),
            clock=sha(fixed.encode(tm)),attacks=sha(fixed.encode([(a,m,h) for a,u,m,h in ns])),
            flows=sha(fixed.encode([(l.get('flow54'),l.get('ending54')) for l in p['voicelines']])))
def compare(p,q,expected):
    a=validate(p,expected);b=validate(q,expected)
    for k in ('key','bass','registration','instrument','seed','structure','expanded','meter','time_signature','cadential','counterpoint'):
        assert p[k]==q[k],k
    for k in ('notes','priors','motions','wave','ending','clock','attacks','flows','checks'):assert a[k]==b[k],k
    assert len(a['joins'])==len(b['joins'])
    for x,y in zip(a['joins'],b['joins']):
        assert all(x[k]==y[k] for k in ('i','carry','quality','bass','after'))
        assert y['before']>=x['before']
    edits=[]
    for x,y in zip(p['fingering']['assignments'],q['fingering']['assignments'],strict=True):
        assert dict(x,end=y['end'])==y and y['end']>=x['end']
        if x!=y:edits.append([x['tick'],x['pitch'],x['track'],x['end'],y['end']])
    if edits:
        assert edits==[list(v) for v in sorted(q['round024']['arrival61']['changes'])]
        assert a['midi']!=b['midi']
    else:assert a['midi']==b['midi'] and q['fingering']==p['fingering']
    return dict(before=a,after=b,edits=edits)
def main(stage):
    init()
    import reader
    cases=get(D/'panel.json')
    design=get(D/'frozen.json')['designs']
    data=[];totals=Counter();captures=[]
    for (key,cfg,clock),(_,p,r) in zip(configs(stage),load(stage),strict=True):
        expected=design[cases[int(key)]['line']]['approaches'] if stage=='held' else None
        q=None
        try:
            with install(), (fixed.fixed(clock) if clock else nullcontext()):q=reader.chains(**cfg)
            assert p is not None
            trial=compare(p,q,expected)
            if stage=='held':
                assert all(row['quality']==cases[int(key)]['degree'] for row in trial['after']['joins'])
            totals.update(played=1,changed=bool(trial['edits']),motions=trial['after']['motions'],priors=trial['after']['priors'],
                         waves=trial['after']['wave'],issues=len(trial['after']['checks']),joins=len(trial['after']['joins']),
                         before=sum(x['passed'] for x in trial['before']['joins']),after=sum(x['passed'] for x in trial['after']['joins']))
            data.append(dict(key=key,**trial))
            print(key,'ok',trial['edits'],flush=True)
        except reader.NoReading as exc:
            data.append(dict(key=key,refusal=str(exc),previous=r))
            totals['refused']+=1
        except Exception:
            reason=traceback.format_exc()[-1200:]
            print(key,reason,flush=True)
            data.append(dict(key=key,error=reason))
            totals['errors']+=1
        captures.append((key,q))
    (OUT/(stage+'-proposal.gz')).write_bytes(gzip.compress(pickle.dumps(captures,5),mtime=0))
    result=dict(seal=SEAL,lock=FROZEN,proposal=sha((D/'arrival61.py').read_bytes()),totals=totals,rows=data)
    print(totals)
    out=D/(stage+'.json')
    if out.exists():assert fixed.encode(result)==fixed.encode(get(out))
    else:out.write_bytes(fixed.encode(result)+b'\n')
if __name__=='__main__':main(sys.argv[1])

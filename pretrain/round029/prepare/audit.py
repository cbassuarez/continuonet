"""Audit local trusted replay records against decoded contacts, then write only compact descriptors."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import HERE,PRIOR,OUT,pin,panels,m,g,reader,keyaudit,substitution15,json,pickle,gzip,sha256
from collections import Counter
from copy import deepcopy
import overlap
import mr09,legacy06

def describe(p,item):
    midi=reader.verified28(p)
    notes,tempo,ppq=d=keyaudit.decode(midi)
    time=keyaudit.clock(tempo)
    assert keyaudit.scan(*d)['passed'] and substitution15.verify(*d,m.finger(p))
    cfg=item['cfg']
    marks=g.written(p,{})
    assert len(marks)==cfg['passes']
    assert all(v['degree']==item['degree'] for v in marks.values())
    counts=[]
    for i,r in sorted(marks.items()):
        a,b=p['structure'][i:i+2]
        start,join,end=(round(v*ppq) for v in (a['t'],b['t'],b['t']+b['d']))
        src,dst=a['voicing'],b['voicing']
        root=b['b']%12
        assert root==r['local_pc'] and a['b']-b['b']==1 and len(src)==3
        assert any(t==join and h==0 and k==b['b'] for t,u,k,h in notes)
        third=4 if item['degree']=='V' else 3
        assert b['degrees'][3]==(root+third)%12
        steps={0:0,5:third-5,10:-3}
        assert {(k-root)%12 for k in src}==set(steps)
        targets=tuple(k+steps[(k-root)%12] for k in src)
        held,=[k for k in src if k%12==root]
        before=[(t,u,k) for t,u,k,h in notes if h==2 and t<join and u>start]
        after=[(t,u,k) for t,u,k,h in notes if h==2 and t<end and u>join]
        ties=[t for t in before if t[2]==held and t[0]<join<t[1]]
        flags=[]
        if targets!=tuple(dst):flags.append('motion')
        if len(ties)!=1:flags.append('tie')
        early={(k-root)%12 for t,u,k in after if t<=join+(end-join)//5<u}
        if third not in early or len(early&{3,4})==2:flags.append('third')
        def cover(data,x,y,key):
            return sum(min(y,u)-max(t,x) for t,u,k in data if k==key)/(y-x)
        if any(cover(before,start,join,j)<.2 or cover(after,join,end,k)<.2
               for j,k in zip(src,targets) if j!=held):flags.append('duration')
        ms=None
        if 'motion' not in flags and 'tie' not in flags:
            ms=[overlap.longest(notes,x,y,grip,bass,ties[0],time)/(1000*ppq)
                for x,y,grip,bass in [(start,join,src,a['b']),(join,end,dst,b['b'])]]
        counts.append(dict(slot=i,held=held,issues=flags,contacts=len(before),
                extra=sum(k not in src and t>=start for t,u,k in before),
                ms=None if ms is None else [round(v,5) for v in ms],
                support=bool(ms and not flags and min(ms)>=80)))
    summary=dict(midi=sha256(midi).hexdigest(),contacts=len(notes),right=sum(n[3]==2 for n in notes),
                 transfers=len(m.transfers(m.finger(p))),
                 active=sum(v['contacts']>3 for v in counts),off_grip=sum(v['extra']>0 for v in counts),
                 support=sum(v['support'] for v in counts),clean=sum(not v['issues'] for v in counts))
    return summary,counts,d

def verify_pair(old,new,item,oldproof,newproof):
    info=new['round024']
    meta=info['prepare29']
    oldinfo=old['round024']
    prior=oldinfo['ground28']
    assert not prior['selected'] and prior['faults']
    assert any(v['reason']=='Earlier finger' for v in prior['refusals'])
    assert meta['source']==oldinfo['sha256']==prior['source'] and meta['source']!=info['sha256']
    assert prior['refusals']==info['ground28']['refusals'] and meta['dual']
    oldcounts,x=oldproof
    newcounts,y=newproof
    assert x[1:]==y[1:]
    assert all(r['support'] for r in newcounts)
    assert [(r['slot'],r['held'],r['ms']) for r in newcounts]==[(r['slot'],r['held'],r['ms']) for r in meta['overlap']]
    assert not all(r['support'] for r in oldcounts)
    lo,start=meta['window']
    slot=prior['faults'][0]['slot']
    assert [lo,start]==[round(s['t']*960) for s in old['structure'][slot-1:slot+1]]
    assert old['structure'][:slot]==new['structure'][:slot]
    assert all(old[k]==new[k] for k in ('seed','registration','key','bass','meter','instrument','expanded'))
    def prefix(p):return [a for a in p['actions'] if a['hand']!='R' or round(a['on']*960)<start]
    def pinned(d):return [n for n in d[0] if n[3]!=2 or n[0]<start]
    assert prefix(old)==prefix(new) and pinned(x)==pinned(y)
    assert g.commitments(old,lo)==g.commitments(new,lo)
    assert m.transfers(m.finger(old))==m.transfers(m.finger(new))
    edits={(a,k):[f,h] for a,k,f,h in meta['edits']}
    assert edits and len(edits)==len(meta['edits'])
    planned=deepcopy(old)
    for n in m.finger(planned):
        key=(n['tick'],n['pitch'])
        if n['track']==2 and key in edits:
            f,h=edits.pop(key)
            assert lo<=n['tick']<start and n['finger']==f!=h and 'transfer' not in n
            n['finger']=h
    assert not edits and substitution15.verify(*x,m.finger(planned))
    assert g.commitments(planned,start)==g.commitments(new,start)
    proposal=dict(new,round022=info)
    g.prove(planned,proposal,start,info['omit'])
    assert proposal['fingering']==new['fingering']
    try:g.prove(old,dict(proposal),start,info['omit'])
    except ValueError as exc:assert str(exc)=='Earlier finger'
    else:raise AssertionError('Original finger accepted')
    tamper=deepcopy(new)
    tamper['round024']['prepare29']['edits'][0][3]=0
    try:reader.verified28(tamper)
    except ValueError:pass
    else:raise AssertionError('Altered evidence accepted')
    legacy06._check(new,reader.verified28(new),new['mr06']['exercise'],{})
    mr09.verify(new,y)
    marks=g.written(new,{})
    assert not any(r['faults'] for r in g.policy.inspect(new,{r['event']:r['degree'] for r in marks.values()}))
    def margins(p):
        physical=reader.performance(p)['summary']['physical']
        assert not physical['missing'] and not physical['unresolved_exact']
        return physical['R']['min_margin_ms']
    cutoff=max(round((new['structure'][i+1]['t']+new['structure'][i+1]['d'])*960) for i in marks)
    def ending(d):return [n for n in d[0] if n[3]==2 and n[1]>cutoff]
    return dict(edits=meta['edits'],suppressed=meta['suppressed'],pinned=meta['pinned'],
        old=oldcounts,new=newcounts,window=meta['window'],prior_hand28='hand28' in oldinfo,
        margin=[margins(old),margins(new)],
        changed_finish=(ending(x)!=ending(y)) if item['cfg'].get('finish') else None)

def row(label,i,item,prev):
    path=OUT/(label+'-'+str(i)+'.pkl.gz')
    saved=pickle.loads(gzip.decompress(path.read_bytes()))
    assert saved['pin']==pin and saved['item']==item and saved['label']==label and saved['i']==i
    record=saved['result']
    old,new=record['old'],record['new']
    cfg=item['cfg']
    data=dict(label=label,i=i,design=item['design'],degree=item['degree'],seed=cfg['seed'],
              instrument=cfg['instrument'],school=cfg['school'],passes=cfg['passes'],
              checks=[v.get('reason','selected') for v in record['offers']])
    assert old.get('declined')==new.get('declined')
    if 'declined' in old:return dict(data,declined=old['declined'])
    assert record['calls']==1
    x=old['p']
    y=new['p']
    before,events,d=describe(x,item)
    if prev and 'guides' in prev:
        assert [r['issues'] for r in events]==[r['issues'] for r in prev['guides']]
    t=x['round024']
    prior=t.get('ground28',{})
    data.update(ordinary_selected=prior.get('selected',False),baseline=before,
                faults=len(prior.get('faults',[])),
                refusals=[v['reason'] for v in prior.get('refusals',[])],
                refused=any(v['reason']=='Earlier finger' for v in prior.get('refusals',[])))
    if 'prepare29' not in y['round024']:
        assert x['round024']['evidence']==y['round024']['evidence']
        return data
    assert data['refused'] and not data['ordinary_selected']
    after,new_events,e=describe(y,item)
    detail=verify_pair(x,y,item,(events,d),(new_events,e))
    return dict(data,prepared=after,detail=detail)

def summary(rows):
    played=[r for r in rows if 'baseline' in r]
    selected=[r for r in played if 'prepared' in r]
    def arm(name):
        s=Counter()
        for r in played:
            v=r.get(name,r['baseline'])
            for k in ['support','clean']:
                s[k]+=v[k]
                s[k+'_all']+=int(v[k]==r['passes'])
            s['approaches']+=r['passes']
            for k in ('active','off_grip','contacts','right','transfers'):s[k]+=v[k]
        return dict(s)
    return dict(requests=len(rows),played=len(played),native_wins=sum(v['ordinary_selected'] for v in played),
        failed_native=sum(bool(v['faults']) and not v['ordinary_selected'] for v in played),
        native_refusals=Counter(k for v in played if not v['ordinary_selected'] for k in v['refusals']),
        attempts=sum(v['passes'] for v in rows),
        earlier_finger=sum(v['refused'] for v in played),
        searches=sum(bool(v['checks']) for v in played),results=Counter(v for r in played for v in r['checks']),
        gains=[r['i'] for r in selected],designs=sorted(set(r['design'] for r in selected)),
        baseline=arm('baseline'),prospective=arm('prepared'))

def audit():
    overlap.check_boundaries()
    rows=[]
    partial='--partial' in sys.argv
    for label,items,expected in panels():
        for i,(item,prev) in enumerate(zip(items,expected,strict=True)):
            if partial and not (OUT/(label+'-'+str(i)+'.pkl.gz')).exists():continue
            try:rows.append(row(label,i,item,prev))
            except Exception:
                print(label,i,item,flush=True)
                raise
    sums={}
    for label in ['fresh','pilot','test','whole']:
        pool=[r for r in rows if r['label']==label]
        sums[label]=summary(pool)
        print(label,sums[label],flush=True)
        if label=='fresh':
            sums['designs']={i:summary([r for r in pool if r['design']==i]) for i in range(8)}
    if partial:return
    previous=json.loads((PRIOR/'anticipation/results.json').read_bytes())
    selected={str(r['i']) if r['label']=='test' else r['label']:r['prepared']['midi']
              for r in rows if 'prepared' in r and r['label']!='fresh'}
    assert selected=={k:v['attempts'][v['first']['strict']]['dual']['midi']
                      for k,v in previous['cases'].items() if 'strict' in v['first']}
    result=dict(freeze=sha256((HERE/'frozen.json').read_bytes()).hexdigest(),summary=sums,rows=rows)
    (HERE/'results.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'),default=lambda a:a.item())+'\n')

if __name__=='__main__':audit()

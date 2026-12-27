"""Retrospective coverage of one pre-reservation trace per sealed R039 request."""
from collections import Counter
from pathlib import Path
import json,gzip,pickle,sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from save import c,t,HERE,OUT,PANELS,jobs,filename,check

BASIC={'place','spread','resolution'}


def tick(x):
    return round(960*x)


def collect(index,job):
    # Read only this run's own ignored, locally generated snapshot. Never load outside data.
    panel,i,item,midi,fingers=job
    f=filename(panel,i)
    assert (panel,i,f.name)==(index['panel'],index['index'],index['path'])
    raw=f.read_bytes()
    assert t.sha(raw)==index['digest']
    pair=pickle.loads(gzip.decompress(raw))
    assert (panel,i,item['cfg'])==(pair['panel'],pair['index'],pair['cfg'])
    assert (index['source'],index['final'])==check(pair,pair['final'],midi,fingers)
    return pair


def support(p,i):
    s=p['structure'][i]
    t,z=map(tick,(s['t'],s['t']+s['d']))
    right=[n for n in p['actions'] if n['hand']=='R' and tick(n['on'])<z and tick(n['end'])>t]
    active=[n for n in right if tick(n['on'])>=t]
    kept=[n for n in right if tick(n['on'])<t]
    assert active==[n for n in p['actions'] if n['hand']=='R' and n['i']==i]
    trace=p['voicelines'][i]
    plain=not any(n['kind'] not in BASIC for n in active)
    base=trace.get('action')=='base'
    tied=len(kept)==1 and kept[0]['m']%12==s['b']%12
    two=len(active)==2
    exact=sorted(n['m'] for n in right)==list(s['voicing'])
    early=all(tick(n['on'])<=t+(z-t)//5<tick(n['end']) for n in right)
    return dict(plain=plain,base=base,tied=tied,two=two,exact=exact,early=early,
                strict=bool(base and plain and tied and two and exact and early))


def contours(before,after,i):
    old,new=(piece['structure'][i] for piece in (before,after))
    t,z=map(tick,(old['t'],old['t']+old['d']))
    line=before['voicelines'][i]
    voices=line.get('strikes',())
    attacks=[n for n in before['actions'] if n['hand']=='R' and t<=tick(n['on'])<z]
    assert attacks==[n for n in before['actions'] if n['hand']=='R' and n['i']==i]
    keys={(n['m'],tick(n['on'])):tick(n['end']) for n in attacks}
    assert len(keys)==len(attacks)
    assigned=Counter((m,x) for rank in voices for m,x,y in rank)
    flags=dict(unplaced=sum(k not in assigned for k in keys),unverified=sum(k not in keys for k in assigned),
               ambiguous=sum(n>1 for n in assigned.values()),end_mismatch=0,
               nonincreasing=0,same_pitch_only=0,overlap=0)
    sequences=[]
    for r,seq in enumerate(voices):
        if not seq:continue
        valid=all((m,x) in keys and assigned[m,x]==1 for m,x,y in seq)
        timed=all(x<u for (_,x,_),(_,u,_) in zip(seq,seq[1:]))
        if not timed:flags['nonincreasing']+=1
        if not valid or not timed:continue
        flags['end_mismatch']+=sum(min(z,keys[m,x])!=y for m,x,y in seq)
        pitches=[m for m,x,y in seq]
        times=[x for m,x,y in seq]
        delta=[n-m for m,n in zip(pitches,pitches[1:])]
        if len(seq)>=2 and not any(delta):flags['same_pitch_only']+=1
        if not any(delta):continue
        single=all(keys[m,x]<=u for (m,x,y),(n,u,v) in zip(seq,seq[1:]))
        flags['overlap']+=int(not single)
        signs=''.join('+' if d>0 else '-' if d<0 else '=' for d in delta)
        reverse='+' in signs and '-' in signs
        aba=[(m,n-m) for m,n,k in zip(pitches,pitches[1:],pitches[2:]) if m==k!=n]
        steps=[(m,d) for m,d in aba if abs(d)<=2]
        role=next((j for j,pc in new['degrees'].items() if new['voicing'][r]%12==pc),None)
        exact_moving=any(m==new['voicing'][r] for m,d in steps) and role in (3,5)
        heard=any(r==v['rank'] and pitches==list(v['keys']) for v in line.get('heard13',[]))
        sequences.append(dict(rank=r,pitches=pitches,ticks=times,role=role,signs=signs,
            min_gap=min(y-x for x,y in zip(times,times[1:])),single=single,reverse=reverse,
            three=len(seq)>=3,returning=bool(aba),step=bool(steps),exact_moving=exact_moving,heard13=heard))
    labels=Counter(n['kind'] for n in attacks)
    nonbasic=sum(v for k,v in labels.items() if k not in BASIC)
    def any_rank(k):
        return any(seq[k] for seq in sequences)
    return dict(right=len(attacks),times=len({x for m,x in keys}),labels=labels,nonbasic=nonbasic,
            extra=bool(nonbasic),three_keys=len(attacks)>=3,three_times=len({x for m,x in keys})>=3,
            motion=bool(sequences),multiple=len(sequences)>=2,
            separated=any(r['min_gap']>=45 for r in sequences),nonoverlap=any_rank('single'),
            **{k:any_rank(k) for k in ('three','reverse','returning','step','exact_moving','heard13')},
            flags=flags,sequences=sequences)


def inspect(pair):
    import keyaudit
    from r038 import answer38
    from r028 import ground28
    p,q=pair['source'],pair['final']
    trace=q['round024']
    log=trace['ground28']
    slots=ground28.written(q,{})
    assert len(slots)==pair['cfg']['passes']
    assert len(p['structure'])==len(q['structure'])
    reserved=set(log.get('held',()))
    assert reserved<=slots.keys()
    assert (bool(reserved)==log['selected'])
    issues={n['slot']:n['issues'] for n in log['faults']}
    if reserved:assert reserved=={i for i in slots if i>=min(issues)}
    raw=keyaudit.decode(pair['final_midi'])
    result=[]
    for j,slot in slots.items():
        i=j+1
        a,b=q['structure'][j:i+1]
        assert set(a['degrees'])=={7,6,3} and set(b['degrees'])=={8,5,3}
        assert (i+1==len(q['structure']))==(slot['clause']=='terminal')
        assert all(b[k]==p['structure'][i][k] for k in ('event','b','t','d','degrees'))
        post=support(q,i)
        try:
            answer38.original(q,i,raw)
            guard='passed'
        except answer38.Decline as exc:
            guard=str(exc)
        result.append(dict(panel=pair['panel'],index=pair['index'],slot=i,degree=pair['degree'],
            design=pair['design'],instrument=pair['cfg']['instrument'],school=pair['cfg']['school'],
            stage=slot['clause'],selected=log['selected'],reserved=j in reserved,terminal=i+1==len(q['structure']),
            mode='continued' if 'continued39' in log else 'earlier' if 'earlier' in log else 'original',
            recovery='recovered28' in p['round022'],faulty=j in issues,issues=issues.get(j,[]),omitted=i in trace['omit'],guard=guard,
            support=post,**contours(p,q,i)))
    return result


def count(rows):
    def total(k):
        return sum(r[k] for r in rows)
    seq=[s for r in rows for s in r['sequences']]
    intervals={tuple(n-s['pitches'][0] for n in s['pitches']) for s in seq}
    sites={k:len({(r['panel'],r['index']) for r in rows if r[k]}) for k in
           ('extra','three_keys','motion','three','step','exact_moving')}
    return dict(positions=len(rows),readings=len({(r['panel'],r['index']) for r in rows}),
                right=total('right'),nonbasic=total('nonbasic'),
                **{k:total(k) for k in ('extra','three_keys','three_times','motion','separated','nonoverlap',
                    'multiple','three','reverse','returning','step','exact_moving','heard13')},
                flags=sum((Counter(r['flags']) for r in rows),Counter()),
                rank_count=len(seq),interval_shapes=len(intervals),direction_shapes=len({s['signs'] for s in seq}),
                readings_by_measure=sites,
                combinations=Counter(''.join('1' if r[k] else '0' for k in ('extra','three_keys','motion')) for r in rows))


def report(rows):
    reserved=[r for r in rows if r['reserved']]
    nonterminal=[r for r in reserved if not r['terminal']]
    plain=[r for r in nonterminal if r['support']['plain']]
    strict=[r for r in plain if r['support']['strict']]
    eligible=[r for r in strict if r['guard']=='passed']
    target=plain
    by={}
    for field in ('panel','mode','degree','instrument','stage','faulty'):
        by[field]={str(k):count([r for r in target if r[field]==k]) for k in sorted({r[field] for r in target})}
    return dict(written=len(rows),recovery_readings=len({(r['panel'],r['index']) for r in rows if r['recovery']}),
        reserved_after_recovery=sum(r['recovery'] for r in reserved),reserving_readings=len({(r['panel'],r['index']) for r in reserved}),
        reserved=len(reserved),nonterminal=len(nonterminal),support=Counter(k for r in nonterminal
                    for k,v in r['support'].items() if v),plain=count(plain),strict=count(strict),guard=count(eligible),
        strict_guard=Counter(r['guard'] for r in strict),previous_guard=Counter(r['guard'] for r in nonterminal),omitted=sum(r['omitted'] for r in plain),
        by=by,labels=sum((Counter(r['labels']) for r in target),Counter()))


def main():
    c.enter()
    index=json.loads((OUT/'index.json').read_bytes())
    assert index['method']==t.sha((HERE/'save.py').read_bytes())
    assert len(index['results'])==384
    data=[]
    for r,job in zip(index['results'],jobs(),strict=True):
        pair=collect(r,job)
        data.extend(inspect(pair))
    raw=t.encoded(data)
    (OUT/'slots.json').write_bytes(raw)
    tally=report(data)
    files=[HERE/'save.py',Path(__file__),c.HERE/'capture.py',t.HERE/'trace39.py']
    result=dict(files={p.name:t.sha(p.read_bytes()) for p in files},slots=t.sha(raw),
        pair_ids=t.sha(t.encoded([[v[k] for k in ('panel','index','source','final')] for v in index['results']])),
        pairs=len(index['results']),compressed_bytes=sum(v['size'] for v in index['results']),**tally)
    fields=('panel','index','slot','degree','instrument','stage','mode','faulty','guard','right',
            'times','nonbasic','extra','three_keys','motion','three','reverse','returning','step','exact_moving')
    sites=HERE/'sites.csv'
    with sites.open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(fields)
        for row in data:
            if row['reserved'] and not row['terminal'] and row['support']['strict']:
                writer.writerow(int(row[k]) if isinstance(row[k],bool) else row[k] for k in fields)
    result['sites']=t.sha(sites.read_bytes())
    (HERE/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print({k:v for k,v in tally.items() if k not in ('by','labels')})


if __name__=='__main__':
    main()

"""Exact same-solve reference, held notes, and pre-ending diagnostics."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *
import hand28
import keybed,play,voice15,voice11


def hooks():
    return keybed.Bed.commit,play.perform,voice11.Player.ending,voice15.Player.finger,voice15.Player.prepare


def pressure(j):
    m=j['R']['min_margin_ms']
    return m is not None and 0<=m<10


def diagnostics(base,decoded,marks):
    """Independent dry runs on unmodified R027, one target at a time."""
    seq=base['structure']
    cases=[]
    n=len(base['bass'])
    for c in base['cadential']['cadences']:
        arrival=seq[c['arrival']]['event']
        k=seq[c['approach']]['event']
        if k>=arrival or arrival==0:
            continue
        for phase,event in [('preparation',k-1),('approach',k)]:
            if event>0 and event not in marks:
                where='terminal' if arrival==n-1 else 'turnaround' if arrival in marks else 'interior'
                cases.append((where,phase,event,c['kind']))
    if not cases:
        return []
    joints=sorted(set(marks)|{v[2] for v in cases})
    source=physical24.analyze(base,decoded,clauses=joints)
    out=[]
    for where,phase,event,kind in cases:
        j=source['joins'][event-1]
        trial,res=hand28.fingers(base,decoded,source,event,sorted(set(marks)|{event}))
        if trial is not base:
            assert legacy06.encode(trial)==legacy06.encode(base)
        out.append(dict(where=where,phase=phase,event=event,kind=kind,status=res['status'],
                 held=len(j['R']['held']),tight=pressure(j),margin=res.get('margin_ms'),scope=res.get('range')))
    return out


def signals(report,marks,returns):
    rows=[]
    for event in marks:
        j=report['joins'][event-1]
        r=j['R']
        rows.append(dict(event=event,where='return' if event in returns else 'clause',
                         held=r['held'],inner=r['held_inner'],tight=pressure(j),margin=r['min_margin_ms'],
                         motions=len(j['obligations']),at_cut=len(r['busy_before'])))
    return rows


def independent(before,after,base,p,source,other,decision):
    """Read all instruments, notes and assignments without the candidate helper."""
    ns,t,q=before
    altered,clock,ppq=after
    assert t==clock and q==ppq==960
    assert keyaudit.scan(*after)['passed'] and substitution15.verify(*after,p['fingering']['assignments'])
    for k in ('registration','instrument','seed','bass','key','meter','structure','expanded','cadential','counterpoint'):
        assert base[k]==p[k]
    assert not other['summary']['missing'] and not other['summary']['unresolved_exact']
    i=decision['event']
    j=source['joins'][i-1]
    cut=j['tick']
    start=base['bass'][i][1]
    stop=round((start+base['bass'][i][2])*960)
    ticks=0 if decision['status']=='fingers' else p['round022']['wait27']['shift_ticks']
    def shift(x,h):
        return x+ticks if cut<=x<stop and h==2 else x
    shifted=sorted((shift(a,h),u,m,h) for a,u,m,h in ns)
    assert shifted==altered
    if ticks:
        assert ns!=altered and other['joins'][i-1]['R']['breath']
    else:
        assert base['actions']==p['actions'] and base['voicelines']==p['voicelines']
        assert base['trajectory']==p['trajectory']
    later=0
    for a,b in zip(source['joins'],other['joins'],strict=True):
        assert a['L']==b['L'] and a['R']['held']==b['R']['held']
        assert a['obligations']==b['obligations']
        m,n=a['R']['min_margin_ms'],b['R']['min_margin_ms']
        if a['event']==i:
            assert 0<=m<10 and n>=m+10-1.e-7
        elif n is not None:
            assert n+1.e-7>=(10 if m is None else min(m,10))
            if m is not None and n<m-1.e-7:
                later+=1
    old=base['fingering']['assignments']
    new=p['fingering']['assignments']
    notes={(n['tick'],n['track'],n['pitch']):n for n in new}
    changed=[]
    for n in old:
        row=notes.pop((shift(n['tick'],n['track']),n['track'],n['pitch']))
        assert row['end']==n['end'] and row.get('transfer')==n.get('transfer')
        if row['finger']!=n['finger']:
            assert not ticks and n['track']==2 and n['tick']>=cut and 'transfer' not in n
            changed.append((n['tick'],n['pitch'],n['finger'],row['finger']))
    assert not notes and (bool(changed)!=bool(ticks))
    rank={n['event'] for n in source['contacts'] if (n['tick'],n['pitch']) in {(a,m)for a,m,f,g in changed}}
    assert rank.issubset({i,i+1})
    held=[k for k in source['contacts'] if k['track']==2 and k['tick']<cut<k['end']]
    return dict(fingers=changed,through_next=i+1 in rank,wait_ticks=ticks,
           left=sum(n['track']!=2 for n in old),prior=sum(n['track']==2 and n['tick']<cut for n in old),
           held=len(held),inner=len(j['R']['held_inner']),obligations=len(j['obligations']),
           transfers=sum('transfer'in n for n in old),later_lower=later,total=len(ns))


def process(spec):
    cfg=spec['cfg']
    record={k:spec[k] for k in ('group','name')}
    record.update(seed=cfg['seed'],meter=cfg['meter'],instrument=cfg.get('instrument','harpsichord'))
    marks=tuple(cfg.get('clauses',()))
    original=hooks()
    def compute(base,packet,respond):
        before=ledger24.fingerprint(base)
        raw=legacy06.encode(base)
        data=keyaudit.decode(raw)
        returns=hand28.returns(base)
        events=sorted(set(marks)|set(returns))
        source=physical24.analyze(base,data,clauses=events)
        history=signals(source,events,returns)
        diagnostics_before=diagnostics(base,data,events)
        seen=[]
        p=hand28.plan(base,packet,respond,clauses=marks,report=seen)
        assert ledger24.fingerprint(base)==before and hooks()==original
        record.update(original=sha256(raw).hexdigest(),boundaries=history,report=seen,diagnostics=diagnostics_before)
        assert record['original']==base['round022']['sha256']
        if 'original'in spec:
            assert spec['original']==record['original']
        if p is not base:
            result=p['round022']['hand28']
            out=legacy06.encode(p)
            after=keyaudit.decode(out)
            other=physical24.analyze(p,after,clauses=events)
            details=independent(data,after,base,p,source,other,result)
            if result['status']=='fingers':
                assert raw==out
            else:
                for blob in (raw,out):
                    (OUT/(sha256(blob).hexdigest()+'.mid')).write_bytes(blob)
            record.update(status=result['status'],chosen=result['event'],out=details,margin=result['margin_ms'])
        else:
            record.update(status='same')
        return p
    prior=binds26.plan
    phrase=phrasing24.plan
    def early(p,packet,respond):
        base=prior(p,packet,respond)
        return base if marks else compute(base,packet,respond)
    def later(p,events,packet,respond):
        q,actions=phrase(p,events,packet,respond)
        return compute(q,packet,respond),actions
    try:
        with patch.object(binds26,'plan',early),patch.object(phrasing24,'plan',later):
            p=reader.round027(**cfg)
    except reader.NoReading as exc:
        record.update(declined=[e['stage'] for e in exc.args[1]],new_decline='original'in record)
        return record
    finally:
        assert hooks()==original and prior==binds26.plan and phrase==phrasing24.plan
    proof=reader.performance(p)
    assert proof['midi']==sha256(reader.verified26(p)).hexdigest()
    assert (proof['midi']==record['original'])==(record['status']!='wait')
    record.update(result=proof['midi'])
    return record


def old():
    logs=[]
    for key in ('pilot','fresh','controls'):
        logs+=json.loads((SOURCE/(key+'.json')).read_bytes())['rows']
    result=[]
    for record,spec in zip(logs,previous(),strict=True):
        assert record['seed']==spec['cfg']['seed']
        result.append(dict(spec,original=record['original']))
    return result


def counts(rows):
    return dict(total=len(rows),played=sum('result'in r for r in rows),errors=sum('error'in r for r in rows),
      new_declines=sum(r.get('new_decline',False) for r in rows),kinds=Counter(r['status'] for r in rows if 'status'in r),
      tight=sum(any(q['tight']for q in r.get('boundaries',())) for r in rows),
      offered=Counter(q['status']for r in rows for q in r.get('report',())))


def run(items,name,lock):
    check()
    results=[]
    with (OUT/(name+'.jsonl')).open('w') as out:
        for k,spec in enumerate(items):
            try:
                record=process(spec)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                record=dict(name=spec['name'],seed=spec['cfg']['seed'],error=type(exc).__name__,detail=str(exc)[:160])
            print(json.dumps(record,sort_keys=True),file=out,flush=True)
            results.append(record)
            if (k+1)%16==0:
                print(k+1,counts(results),flush=True)
    check()
    print(name,counts(results))
    save(HERE/(name+'.json'),dict(lock=lock,counts=counts(results),rows=results))


if __name__=='__main__':
    if sys.argv[1]=='old':
        run(old(),'old',digest(HERE/'hand28.py'))
    elif sys.argv[1]=='new':
        from designs import freeze
        assert json.loads((HERE/'frozen.json').read_bytes())==freeze()
        run(freeze()['items'],'new',digest(HERE/'frozen.json'))

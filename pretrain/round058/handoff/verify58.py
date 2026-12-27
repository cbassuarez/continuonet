"""Run intact, declined and accepted studies at the same native handoff."""
from pathlib import Path
from collections import Counter
import sys,traceback,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from subjects import D,ROOT,OUT,guard,init,requests,choose,inspect,pin,deepcopy
from subjects import digest

def variants(label,stage,i,kind):
    yield 'off',dict(stroke=dict(mode='off'))
    target=stage=='cut' or label.startswith('rise')
    yield 'alt',dict(stroke=dict(mode='alternate',**(dict(event=i) if target else {})))
    if kind in ('held_up','crush'):
        yield kind,dict(stroke=dict(mode=kind,event=i))
    yield 'pince',dict(pince=dict(event=i) if kind=='pince' or stage=='cut' else {})

def unchanged_lower(old,new,log):
    old,new=list(old),list(new)
    d,=[d for d in log['decisions'] if d['event']==log['event']]
    a,x,b=d['notes']
    assert a[2]==b[2] and a[2]-x[2] in (1,2)
    root,=[r for r in old if guard.note(r)==(a[0],b[1],a[2],0)]
    old.remove(root)
    for row,h,f in zip((a,x,b),(0,1,1),log['fingers'],strict=True):
        r,=[r for r in new if guard.note(r)==(*row,h)]
        assert r['finger']==f and r['hand']=='L'
        if h==0:assert dict(r,end=b[1])==root
        new.remove(r)
    assert sorted(map(guard.ledger24.canonical,old))==sorted(map(guard.ledger24.canonical,new))

def verify(p,q,before,req,ask):
    from r058 import order58
    from r044 import back44
    from r024 import ledger24
    after=inspect(q,req)
    lower='pince' in ask
    t=q['round024']
    source=p['round024']
    log=t['pince' if lower else 'strokes24']
    status=log['status']
    assert status in (('explicit','declined') if 'off'!=ask.get('stroke',{}).get('mode') else ('off',))
    assert log['reference']==before['midi']
    if not lower:assert log['source_evidence']==order58.completed(p)['round024']['evidence']
    if before['rise']:assert t['prior52']==source['strokes24']
    for k in ('performance54','memory42'):
        assert t.get(k)==source.get(k),k
    for k in ('structure','bass','seed','trajectory','registration','key','instrument','counterpoint','cadential'):
        assert ledger24.fingerprint(p[k])==ledger24.fingerprint(q[k]),k
    oldlines=p['voicelines']
    lines=deepcopy(q['voicelines'])
    if status=='explicit' and not lower:
        # Re-hearing the touched voice is intended. Every other line must match.
        line=lines[log['change']['slot']]
        for key in ('voices','strikes'): del line[key]
        line.update(log['change']['prior_hearing'])
    assert ledger24.fingerprint(oldlines)==ledger24.fingerprint(lines)
    assert back44.motions(p)==back44.motions(q)
    assert before['clock']==after['clock'] and before['marks']==after['marks']
    rec=dict(status=status)
    if status!='explicit':
        assert before==after and p['actions']==q['actions'] and p['fingering']==q['fingering']
        assert source['join29']==t['join29']
        if status=='declined':
            declines=(log['decisions'] if lower else log['declines'])
            rec['reason']=log.get('reason') or (declines[0].get('reason') if declines else 'no slot')
        return rec
    j=log['event'] if lower else log['change']['event']
    if log['requested'] is not None:assert log['requested']==j
    assert before['midi']!=after['midi'] and before['token']!=after['token']
    x,y=source['join29'],t['join29']
    u,v=[s['after']['body'] for s in (x,y)]
    for k in ('before','pause_ms','edits','resolved','keep'):assert x[k]==y[k],k
    for k in ('starts','stages','instrument','owed','closed','ground51'):assert u.get(k)==v.get(k),k
    assert dict(u['last'],posture=v['last']['posture'])==v['last']
    n=req.get('keep') or len(p['bass'])
    assert j<n
    hm=[k for k,(a,b) in enumerate(zip(u['history30'],v['history30'],strict=True)) if a!=b]
    assert not hm or (not lower and hm==[len(u['history30'])-n+j])
    posture=u['last']['posture']!=v['last']['posture']
    assert not posture or (not lower and j==n-1)
    pairs=((p['fingering']['assignments'],q['fingering']['assignments']),
           (u['physical']['rows'],v['physical']['rows']))
    if lower:
        for old,new in pairs:unchanged_lower(old,new,log)
    else:
        slot=p['structure'][log['change']['slot']]
        assert slot['event']==j
        a,z=[round(960*w) for w in (slot['t'],slot['t']+slot['d'])]
        for old,new in pairs:
            po,pn=guard.region(old,a,z)
            qo,qn=guard.region(new,a,z)
            assert po==qo and pn!=qn
        if before['rise']:assert p['structure'][source['strokes24']['change']['slot']]['event']!=j
    rec.update(event=j,history=hm,posture=posture,midi=after['midi'],token=after['token'])
    return rec

def consume(p,cfg,fixed):
    import reader
    packet=guard.packet(p)
    damaged=deepcopy(packet)
    damaged['body']['physical']['rows'][0]['end']-=1
    try:choose(cfg,fixed,dict(after=damaged))
    except ValueError as err:assert 'Damaged hand history' in str(err),str(err)[:120]
    else:raise AssertionError('Took corrupted hand')
    req=dict(after=packet)
    try:q=choose(cfg,fixed,req)
    except reader.NoReading as err:
        assert 'continued hand' in str(err)
        return dict(refusal=str(err)[:360])
    return inspect(q,req)

def execute():
    seal=init('58')
    import reader
    baseline=json.loads((OUT/'r056.json').read_text())
    assert baseline['archive']=='294b18a1a646025fd7e073ade3a3d4b6ec7d93b9ab074e089fef8684b23c5077'
    fresh=json.loads(pin(ROOT/'local/round057/fresh-baseline.json','730b6045bf138e12852cbe82df5b18aad56c8a94899782c9589d301d7bec9ecf'))['cases']
    cases={};prior=None;failed={}
    def failure(name):
        err=traceback.format_exc()
        failed[name]=err
        print('FAIL',name,err[-450:],flush=True)
    for label,cfg,fixed,stage,keep,i,kind in requests():
        name=label+'/'+stage
        request=dict(keep=keep,after=prior if stage=='return' else None)
        row=cases[name]=dict(trials={})
        control=baseline['cases'][name]
        try:
            if stage=='cut':prior=None
            assert stage!='return' or prior
            if 'error' in control:
                error=control['error'].splitlines()[-1]
                assert error.startswith('reader.NoReading:'),error[:120]
                row['refusal']=error
                try:choose(cfg,fixed,request)
                except reader.NoReading as exc:assert 'reader.NoReading: '+str(exc)==error
                else:raise AssertionError('Different refusal')
            else:
                p=choose(cfg,fixed,request)
                if stage=='cut':prior=guard.packet(p)
                before=inspect(p,request)
                assert before==control,(name,before,control)
                if fixed and stage=='empty':assert fresh[int(label[5:])]['midi']==before['midi']
                row['ordinary']=before
        except Exception:
            failure(name)
            continue
        for kind2,ask in variants(label,stage,i,kind):
            try:
                if 'refusal' in row:
                    try:choose(cfg,fixed,request,**ask)
                    except reader.NoReading as exc:assert 'reader.NoReading: '+str(exc)==row['refusal']
                    else:raise AssertionError('No matching refusal')
                    rec=dict(status='unavailable')
                else:
                    q=choose(cfg,fixed,request,**ask)
                    rec=verify(p,q,before,request,ask)
                    if stage=='after' and rec['status']=='explicit':
                        rec['follow']=[consume(r,cfg,fixed) for r in (p,q)]
                row['trials'][kind2]=rec
            except Exception:failure(name+'/'+kind2)
        print(name,' '.join(k+'/'+s['status'] for k,s in row['trials'].items()),flush=True)
    out=dict(archive=seal,baseline=baseline['archive'],cases=cases,errors=failed)
    (OUT/'full.json').write_text(json.dumps(out,indent=1)+'\n')
    counts=lambda it:dict(sorted(Counter(it).items()))
    summary=dict(archive=seal,parent=baseline['archive'],ordinary=sum('ordinary'in r for r in cases.values()),
        rejected=[k for k,r in cases.items() if 'refusal' in r],errors=list(failed),total=len(cases))
    results=[(k,m,s)for k,r in cases.items()for m,s in r['trials'].items()]
    for what,filterfn in [('all',lambda k:True),('fresh',lambda k:k.startswith('fresh') and k.endswith('/empty')),
        ('cut',lambda k:k.endswith('/cut')),('after',lambda k:k.endswith('/after')),('return',lambda k:k.endswith('/return'))]:
        summary[what]={m:counts(s['status'] for k,n,s in results if m==n and filterfn(k))
            for m in sorted(set(n for k,n,s in results if filterfn(k)))}
    summary['explicit']=[dict(job=k,mode=m,event=s['event'],history=s['history'],posture=s['posture'])for k,m,s in results if s['status']=='explicit']
    summary['automatic']={k:{w:r['ordinary'][w] for w in ['rise','roll','link','ending'] if r['ordinary'][w]} for k,r in cases.items()
           if 'ordinary' in r and any(r['ordinary'][w] for w in ['rise','roll','link','ending'])}
    summary['follow']={k:[r.get('midi','refused') for r in s['follow']] for k,m,s in results if 'follow' in s}
    summary['detail_sha256']=digest((OUT/'full.json').read_bytes())
    (D/'results.json').write_text(json.dumps(summary,indent=1)+'\n')
    print(summary['all'],len(failed))
    assert not failed
if __name__=='__main__':execute()

"""Verify applied fresh rises against actual ticks and the sealed clock."""
import importlib.util,json,os,sys,math
from pathlib import Path
from copy import deepcopy
D=Path(__file__).resolve().parent
helper=D.parents[1]/'round048/guard/check.py'
spec=importlib.util.spec_from_file_location('guard48',helper)
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
ZIP='4c25f98e68dcea8541d39d945cd259208ad9d27f935394ccc6cc0ce3a63f098a'
MODES=('rise','even')
ARC='r030-2-arc'
ARC_CFG=g.CONFIG[ARC]
quiet=((None,None),None,False,None,False)
def init(folder):
    global reader,strokes24,rise49,np,atoms,even
    assert __debug__ and sys.dont_write_bytecode
    for k in 'OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS VECLIB_MAXIMUM_THREADS'.split():os.environ[k]='1'
    path=Path(folder).resolve()
    archive=g.digest(path.with_suffix('.zip').read_bytes())
    if path.name=='player-cc01b511a8f3':assert archive==ZIP
    doc=json.loads((path/'r049/manifest.json').read_bytes())
    assert g.digest(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert path.name=='player-'+doc['sha256'][:12]
    for name,h in doc['files'].items():assert g.digest((path/name).read_bytes())==h
    assert g.digest(helper.read_bytes())=='c3f4b2ef8cd74c59cfb3193dc6849659ea04a4a0d342f52f4497d38c71de1fe2'
    os.chdir(path)
    sys.path.insert(0,str(path))
    import reader,keyaudit,substitution15,numpy as np
    from r024 import ledger24
    from r024.strokes import strokes24
    from r029 import join29
    from r049 import rise49
    for m in (reader,keyaudit,substitution15,ledger24,join29,strokes24):setattr(g,m.__name__.split(".")[-1],m)
    assert Path(reader.__file__).parent==path
    atoms=json.loads((path/'r049/gaps49.json').read_bytes())['atoms']
    even=json.loads((path/'r025/opening/touch25.json').read_bytes())['width']
    return dict(player=doc['sha256'],archive=archive,panel=g.digest(g.PANEL.read_bytes()),
         helper=g.digest(helper.read_bytes()),script=g.digest(Path(__file__).read_bytes()))

def law(mode,seed,i):
    if mode=='even':return dict(cell=None,width=even,ratio=.5)
    draw=float(np.random.default_rng([seed,i,49051]).random())
    cell=next(j for j in range(12) if draw<sum(x[0] for x in atoms[:j+1]))
    _,w,r=atoms[cell]
    return dict(cell=cell,width=w,ratio=r,draw=draw)

def clock(tempo):
    assert tempo[0][0]==0
    return lambda t:sum((min(t,b)-a)*us for (a,us),(b,_) in zip(tempo,list(tempo[1:])+[(t,0)]) if a<t)/960000

def ledger(q):
    notes,tempo,ppq=g.keyaudit.decode(reader.verified49(q))
    assert ppq==960
    ms=clock(tempo)
    annotated=reader.performance(q)
    assert [(a,b) for a,b in annotated['tempo']]==tempo
    contacts=annotated['contacts']
    visible=q['events']
    assert len(notes)==len(contacts)==len(visible)
    for c,(pitch,on,dur,bass) in zip(contacts,visible,strict=True):
        assert pitch==c['pitch'] and bool(bass)==(c['track']==0)
        assert (round(960*on),round(960*(on+dur)))==(c['start'],c['stop'])
        assert abs(ms(c['start'])-c['on_ms'])<.001 and abs(ms(c['stop'])-c['off_ms'])<.001
    return annotated['slots']

def measured(p,q,i,t,mode):
    a,b=[round(960*r[1]) for r in q['bass'][i:i+2]]
    ms=clock(t)
    def grip(s):
        return sorted((n for n in s['fingering']['assignments'] if n['track']==2
                       and a<=n['tick']<b),key=lambda x:x['pitch'])
    before,now=grip(p),grip(q)
    assert len(before)==len(now)==3 and now[0]==before[0]
    assert all(dict(x,tick=y['tick'])==y for x,y in zip(before,now,strict=True))
    assert g.region(p['fingering']['assignments'],a,b)[0]==g.region(q['fingering']['assignments'],a,b)[0]
    on=[ms(n['tick'])-ms(a) for n in now]
    off=[ms(n['end'])-ms(a) for n in now]
    assert q['instrument']=='harpsichord' and ms(b)-ms(a)>=450-1e-8
    assert on[2]<=240 and min(off)-on[2]>=32
    assert max(abs(ms(x['tick'])-ms(y['tick'])) for x,y in zip(before,now))>=35
    target=law(mode,q['seed'],i)
    w=target['width']*1000
    errors=[on[1]-on[0]-w*target['ratio'],on[2]-on[0]-w]
    assert max(map(abs,errors))<=1
    gaps=[y-x for x,y in zip(on,on[1:])]
    assert min(gaps)>=8
    proof=q['strokes24']['change']
    report=proof['observed']
    assert proof['future_refingered']==0 and proof['event']==i
    assert report['law']==target
    for row,n,t0,t1 in zip(report['attacks'],now,on,off,strict=True):
        assert abs(row['on_ms']-t0)<.001 and abs(row['off_ms']-t1)<.001
        assert n['finger']==row['finger'] and row['pitch']==n['pitch']
    assert max(abs(u-v) for u,v in zip(gaps,report['gaps_ms'],strict=True))<=.0011
    return dict(cell=target['cell'],first_ms=round(on[0],6),gaps_ms=[round(v,6) for v in gaps],
                errors_ms=[round(v,6) for v in errors],rms_ms=round(math.hypot(*errors)/math.sqrt(2),6))

def pair(results,name=ARC,i=1,*,bpm=None,req=None,edit=None):
    cfg=g.CONFIG[name].copy()
    if bpm is not None:cfg['bpm']=bpm
    kw={} if req is None else dict(continuation=req)
    if edit:
        def projection(p):
            values=g.project(p,i,edit)
            if edit=='shorten' and p.get('strokes24',{}).get('status')=='explicit':
                rows=g.selected(p,i,edit)
                changed=p['strokes24']['change']['observed']['attacks'][-1]['action']
                action=p['actions'][changed]
                j,=[k for k,r in enumerate(rows) if r['pitch']==action['m'] and r['tick']==round(960*action['on'])]
                ms=clock(g.keyaudit.decode(reader.verified49(p))[1])
                values[j][2]=ms(rows[j]['end']-1)/1000
            return values
        kw['projection']=projection
    kept=deepcopy(req)
    p=reader.chains(**cfg,**kw)
    base,t=g.heard(p)
    score=ledger(p)
    ms=clock(t)
    a,b=[round(960*r[1]) for r in p['bass'][i:i+2]]
    rec=dict(cue=name,event=i,bpm=cfg['bpm'],duration=round(ms(b)-ms(a),6),base=base,
             token=req is not None,keep=(req or {}).get('keep'),after=bool((req or {}).get('after')),projection=edit)
    results.append(rec)
    if req is not None:old=g.token(p,i,edit,req,t)
    outputs={}
    for mode in MODES:
        q=reader.chains(**cfg,stroke=dict(mode=mode,event=i),**kw)
        outputs[mode]=q
        assert g.scope()==quiet and req==kept
        midi,tt=g.heard(q)
        assert t==tt and score==ledger(q)
        for k in ('bass','seed','key','structure','trajectory','registration','meter','instrument'):assert p[k]==q[k],k
        log=q['strokes24']
        assert log['reference']==base and log['source_evidence']==p['round024']['evidence']
        out=rec[mode]=dict(status=log['status'],midi=midi)
        if log['status']=='explicit':
            assert base!=midi
            out.update(measured(p,q,i,t,mode))
        else:
            assert log['status']=='declined' and base==midi and p['fingering']==q['fingering'] and p['actions']==q['actions']
            out['reason']=log['declines'][0]['reason']
        if req is not None:
            now=g.token(q,i,edit,req,tt)
            if log['status']=='declined':assert g.packet(q)==g.packet(p)
            if log['status']=='explicit':
                prev=g.region(old['physical']['rows'],a,b)
                played=g.region(now['physical']['rows'],a,b)
                assert prev[0]==played[0] and played[1]==g.region(q['fingering']['assignments'],a,b)[1]
            for k in ('pause_ms','edits','resolved','keep','before'):
                assert p['round024']['join29'][k]==q['round024']['join29'][k]
            matches=[j for j,(x,y) in enumerate(zip(old['history30'],now['history30'],strict=True)) if x!=y]
            assert not matches or matches==[len(now['history30'])-(req.get('keep') or len(p['bass']))+i]
            out.update(history=matches,posture=old['last']['posture']!=now['last']['posture'])
    print(name,i,cfg['bpm'],rec['duration'],rec['token'],rec['keep'],rec['after'],edit,
          *[rec[m].get('reason',rec[m].get('rms_ms')) for m in MODES],flush=True)
    return outputs

def unit():
    # Independent clocks at a known pulse isolate the predicates before physical solving.
    class Blocked(Exception):pass
    def need(test,msg):
        if not test:raise Blocked(msg)
    results={}
    for mode in MODES:
        cfg=dict(seed=ARC_CFG['seed'],instrument='harpsichord')
        slot=dict(t=0.,d=1.,b=48,event=1)
        def plan(us,offset):
            rows=[dict(m=m,on=offset/960.,end=1.) for m in (60,64,67)]
            return rise49.plan(cfg,slot,rows,mode,lambda k:k*us,need)
        for us in (449999,450000,450001):
            try:path=plan(us,0)
            except Blocked as e:
                assert us==449999 and str(e)=='unsupported opening'
                results[f'{mode}-{us}us']=str(e)
            else:
                assert us>=450000 and len(path)==3
                results[f'{mode}-{us}us']='passed planning'
        target=law(mode,cfg['seed'],1)
        width=target['width']*1000
        latest=math.floor((240-width)*2)
        assert plan(480000,latest)
        try:plan(480000,latest+1)
        except Blocked as e:assert str(e)=='late third attack'
        else:raise AssertionError('late entry')
        results[mode+'-third_ms']=[round(latest*.5+width,6),round((latest+1)*.5+width,6)]
    return results

def errors(whole,short):
    class Cancelled(Exception):pass
    results={}
    for mode in MODES:
        stroke=dict(mode=mode,event=1)
        req=dict(stroke=stroke)
        errs=results[mode]={}
        def reject(label,f,exc=ValueError):
            try:f()
            except exc as ex:errs[label]=[type(ex).__name__,str(ex)[:140]]
            else:raise AssertionError(label)
            assert g.scope()==quiet
        for label,extra in dict(boolean=dict(stroke=dict(stroke,event=True)),negative=dict(stroke=dict(stroke,event=-1)),
            beyond=dict(stroke=dict(stroke,event=6)),float=dict(stroke=dict(stroke,event=1.0)),
            study=dict(study={'mode':'reference'}),opening=dict(opening={}),bass_turn=dict(pince={'event':1}),
            disabled=dict(anticipate=False),projection=dict(projection=lambda p:[]),
            invalid_cut=dict(continuation={'keep':True})).items():
            reject(label,lambda:reader.chains(**ARC_CFG,**(req|extra)))
        reject('foreign_timing',lambda:reader.chains(**ARC_CFG,stroke=dict(stroke,timing=35)),TypeError)
        broken=deepcopy(short[mode])
        g.packet(broken)['body']['history30'][-1]['x'][0]*=-1
        reject('edited_history',lambda:reader.verified49(broken))
        reject('edited_after',lambda:reader.chains(**ARC_CFG,stroke=stroke,continuation={'after':g.packet(broken)}))
        altered=deepcopy(whole[mode])
        altered['strokes24']['change']['observed']['law']['width']+=.001
        reject('law',lambda:reader.verified49(altered))
        edited=deepcopy(whole[mode])
        edited['events'][0][1]+=1/960
        reject('event_table',lambda:reader.verified49(edited))
        seen=[]
        def stop(p):
            seen.append(p.get('strokes24',{}).get('status','plain'))
            if seen[-1]=='explicit':
                assert g.scope()[0]==(2,stop)
                raise Cancelled('candidate')
            return g.project(p,1,None)
        reject('cancel',lambda:reader.chains(**ARC_CFG,stroke=stroke,projection=stop,continuation={'keep':2}),Cancelled)
        assert seen==['plain','explicit']
        for cfg,ref in [({},whole[mode]),({'continuation':{'keep':2}},short[mode])]:
            rerun=reader.chains(**ARC_CFG,stroke=stroke,**cfg)
            assert g.heard(rerun)==g.heard(ref) and rerun['round024']['evidence']==ref['round024']['evidence']
            assert g.scope()==quiet
    return results

def main():
    report=init(sys.argv[1])
    report['unit']=unit()
    results=report['paired']=[]
    def run(*args,expected=None,**kwargs):
        outputs=pair(results,*args,**kwargs)
        if expected is not None:assert all((q['strokes24']['status']=='explicit')==expected for q in outputs.values())
        return outputs
    whole=run(expected=True)
    empty=run(req={},expected=True)
    for m in MODES:assert g.heard(whole[m])==g.heard(empty[m]) and whole[m]['fingering']==empty[m]['fingering']
    run(req={'keep':1},expected=False)
    short=run(req={'keep':2},expected=True)
    for mode in MODES:
        run(req={'after':g.packet(short[mode])},expected=True)
        results[-1]['previous_mode']=mode
    for edit in ('identity','earlier','late','shorten','silence'):
        run(req={},edit=edit,expected=edit in ('identity','earlier'))
    for bpm in (48,100,128,132,133,134,139,144,150,180):run(req={},bpm=bpm)
    run('r024-quick-organ',0,req={},expected=False)
    run('r030-67-rise',1,req={},expected=False)
    for bpm in (139,140,144,148):
        run('r024-quick-harpsichord',0,req={},bpm=bpm,expected=False)
        for m in MODES:
            assert results[-1][m]['reason']==('unsupported opening' if results[-1]['duration']<450 else 'first key is not lowest')
    report['errors']=errors(whole,short)
    for mode in MODES:
        played=[r[mode] for r in results if r[mode]['status']=='explicit']
        report[mode]=dict(total=len(results),accepted=len(played),distinct_midi=len({r['midi'] for r in played}),
              measured_history_changed=sum(bool(r.get('history')) for r in played),
              posture_changed=sum(bool(r.get('posture')) for r in played),
              max_ms=max(abs(v) for r in played for v in r['errors_ms']),
              rms_ms=round(math.sqrt(sum(v*v for r in played for v in r['errors_ms'])/(2*len(played))),6))
        print(mode,report[mode])
    (D/(report['player'][:12]+'.json')).write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()

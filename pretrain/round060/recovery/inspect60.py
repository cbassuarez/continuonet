import sys,os,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel import *
def rows(p):return p['fingering']['assignments']
def signature(r):return tuple(r[k] for k in ('tick','end','pitch','track'))
def investigate(player):
    os.chdir(player);sys.path.insert(0,str(player))
    import reader,keyaudit,grips04,substitution15
    from r054 import flow54,change54,perform54
    from r024 import ledger24
    functions=[grips04.feasible,change54.departure,change54.arrival,flow54.offer,perform54.verify]
    if (player/'r059/free59.py').exists():
        from r059 import free59
        functions.append(free59.broken)
    wanted={f.__code__ for f in functions}
    def profile(frame,event,arg):
        if event!='return' or frame.f_code not in wanted:return
        ctx=frame.f_locals
        name=frame.f_code.co_name
        if name=='verify':attempts.append((ctx['base'],ctx['p'],ctx['flow'],ctx['ending'],ctx['request']))
        elif name=='departure':
            report=dict(kind=name,grips=[ctx.get('before'),ctx.get('after')],selected=arg,
                        last=list(zip(ctx['times'][-4:],ctx['pitches'][-4:])))
            if report not in traces:traces.append(report)
        elif name=='arrival':
            report=dict(kind=name,grip=ctx['p'].env.path[1],cycle=ctx['cycle'],used=arg,target=ctx['m'])
            if report not in traces:traces.append(report)
        elif name=='broken':
            report=dict(kind=name,slot=ctx['slot'])
            if report not in traces:traces.append(report)
    records={}
    for k,cfg in known():
        for mode in ('repeat','flourish'):
            if k=='known-21' and mode=='flourish':continue
            traces=[];attempts=[]
            sys.setprofile(profile)
            try:q=reader.chains(**cfg,**options(mode))
            finally:sys.setprofile(None)
            t=q['round024']['performance54']
            rec=records[k+'-'+mode]=dict(status=t['status'],reasons=t['attempts'],trace=traces,proposals=len(attempts))
            for base,p,flow,ending,request in attempts:
                cut=round(p['structure'][-1]['t']*960)
                def pre(r):return r['tick']<cut or r['track']!=2
                if mode=='repeat':
                    rec['actual']=[s['voicing']for s in p['structure'][:2]]
                    continue
                old={signature(r):r for r in rows(base) if pre(r)}
                new={signature(r):r for r in rows(p) if pre(r)}
                rec['same_prior_contacts']=set(old)==set(new)
                rec['changed']=[[old[t],r]for t,r in new.items()if t in old and old[t]!=r]
                rec['cut']=cut
                rec['earlier_last']=list(old.values())[-4:]
                rec['new_tail']=[r for r in rows(p) if not pre(r)]
                if set(old)==set(new):
                    trial=copy.deepcopy(p)
                    fixed=[copy.deepcopy(old[signature(r)])if pre(r)else r for r in rows(trial)]
                    trial['fingering']['assignments']=fixed
                    decoded=keyaudit.decode(reader.verified54(p))
                    rec['pin_valid']=substitution15.verify(*decoded,fixed)
                    trial['round024']['evidence']=ledger24.evidence(trial)
                    try:rec['repin']=perform54.verify(base,trial,flow,ending,request)
                    except (ValueError,AssertionError) as exc:rec['repin']=str(exc)
            print(k,mode,{kk:vv for kk,vv in rec.items() if kk not in ('earlier_last','new_tail')},flush=True)
    LOCAL.mkdir(exist_ok=True,parents=True)
    (LOCAL/(player.name+'-trace.json')).write_text(json.dumps(records,default=lambda x:x.tolist(),indent=1))
if __name__=='__main__':investigate(Path(sys.argv[1]).resolve())

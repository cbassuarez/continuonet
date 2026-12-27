"""Experimental screens over fixed native hands. Exercise the actual gesture and commit."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys,inspect
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grounds103 import run,L,D,observations
def prepare():
    from r024.ledger24 import evidence
    from r024.bank import safe24,turn24
    from r024.voices import voices24
    from r031 import commit31
    from r047 import bass47
    # Retain every existing protection while comparing one extension at a time.
    import figures
    native=inspect.getsource(safe24.opportunity)
    src=native.replace('policy_fn):','policy_fn, maximum, direction, wait):').replace(
        'duration <= 1.5','duration <= maximum').replace(
        '.get(-1)','.get(direction)').replace(
        'turn = lo + ticks(first)','turn = lo + ticks(first+wait)').replace(
        'ticks(first+second)','ticks(first+second+wait)').replace(
        'if end-back <','if wait and (turn-lo)*3>end-lo or end-back <').replace(
        "a >= lo+ticks(58)","a >= max(lo+ticks(58),turn-ticks(75))")
    scope=dict(vars(safe24))
    exec(compile(src,'<experimental>','exec'),scope)
    opp=scope['opportunity']
    def screen(p,cont):
        tr=p['round024']
        keep=(cont or {}).get('keep') or len(p['bass'])
        ban={i for a,b,*_ in p['counterpoint']['required_motion'] for i in (a,b)}
        ban.update(i for a,*_ in voices24._obligations(p['structure']) for i in (a,a+1))
        ban.update(i for c in tr['details'].get('approaches',()) for i,s in enumerate(p['structure'])
                   if s['event'] in (c['event']-1,c['event']))
        ban.update(tr['omit'])
        slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
        for i,s in enumerate(slots):
            if s.part or i in ban or not 0<s.event<keep-1:continue
            for tag,maximum,sign,delay in [('native',1.5,-1,0),('long',6,-1,0),('upper',6,1,0),
                                       ('late',6,-1,150),('late_up',6,1,150)]:
                r,err=opp(p,s.event,s,lambda *_:None,maximum,sign,delay)
                if tag=='native':
                    assert (r,err)==safe24.opportunity(p,s.event,s,lambda *_:None)
                row=dict(event=s.event,at=s.t,tag=tag,m=s.b,reason=err)
                if not err:
                    log=dict(decisions=[r],reference=tr['sha256'])
                    try:
                        with commit31.window(cont,None):
                            q=turn24._try(p,r,log)
                            q['round024']['pince']=log
                            q['round024']['evidence']=evidence(q)
                            bass47.confirm(p,q,cont,None)
                        row.update(aux=r['aux'],fingers=log['fingers'])
                    except (AssertionError,ValueError)as exc:row.update(fail=str(exc)[:120] or 'native')
                yield row
    return screen
def record():
    run.init('095');screen=prepare()
    out=[]
    for k,c,p in observations():
        if 'failed'in p:continue
        out.append(dict(k=k,roll=p['round024'].get('performance54',{}).get('roll',{}).get('count'),
            options=list(screen(p,c.get('continuation')))))
        if len(out)%16==0:print(k,len(out),flush=True)
    run.write(L/'options.json.gz',out)
def counts(rows):
    counts=defaultdict(Counter)
    sites=defaultdict(Counter)
    tally=Counter()
    for job in rows:
        name,_,mode=job['k']
        tally.update((r['reason'] or r.get('fail') or 'usable') for r in job['options'])
        successes=[r for r in job['options'] if not r['reason'] and not r.get('fail')]
        names={r['tag'] for r in successes}
        groups=[name,mode,'all']
        for group in groups:
            counts[group]['read']+=1
            counts[group]['any']+=bool(names)
            counts[group]['early']+=bool(names & {'long','upper'})
            counts[group].update(names)
        sites[name].update(set(r['event'] for r in successes))
    return dict(readings=counts,positions=sites,tests=tally)
if __name__=='__main__':
    import gzip
    record()
    out=counts(json.loads(gzip.decompress((L/'options.json.gz').read_bytes())))
    (D/'options.json').write_text(json.dumps(out,indent=1)+'\n')
    print(out['readings']['all'])

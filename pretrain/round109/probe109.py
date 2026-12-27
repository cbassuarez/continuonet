"""Listen just before placing a real measured division. Never change the sampled choice."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round095'),str(D.parent/'round098')]
from cross95 import cases,run,pan
import pulse98 as pulse

def grouping(p,events,c):
    t=p.a;w=round(pulse.signature(*p.env.tag['time_signature'])[1]*960)
    x=[a for a,u,m,h,k,r in events if h=='R'and m!=c['m']]
    if not c['previously']:x.append(c['a'])
    x.extend(c['attack'][1:])
    phases=[]
    group=None
    for a in sorted(x):
        if not t<=a<t+w:continue
        if group is None or p.kb.sec(a-group)>.060:
            phases.append(min(11,round((a-t)*12/w)))
            group=a
    return pulse.rhythm(phases,True)
def offer(p,i,chosen,events):
    from r083 import intent83
    pool,idx=p.check109
    assert idx==i and any(x is chosen for x in pool)
    sig=p.env.tag['time_signature']
    w=round(pulse.signature(*sig)[1]*960)
    if p.a%w or p.b-p.a<w or i in p.meter_mask or not p.depth:return
    s=p.env.sl[i]
    if (i in p.kb.cad.starts or i in p.kb.cad.land or s.part or p.env.carry[i]or
        p.log[-1].get('prior')or intent83.prior(i) or getattr(s,'sixth19',None)):return
    a=chosen
    def eq(c):
        return (a['m']==c['m'] and a['rank']==c['rank'] and a['bind']==c['bind']and
          a['previously']==c['previously'] and (a['bind'] or a['keys'][-1]==c['keys'][-1]))
    other=[z for z in pool if eq(z)]
    onset=grouping(p,events,a)
    candidates=[z for z in other if grouping(p,events,z)!=onset]
    exact=[z for z in candidates if z['keys']==a['keys']]
    same=[z for z in candidates if len(z['keys'])==len(a['keys'])and z['source']['family']==a['source']['family']]
    length=[z for z in candidates if len(z['keys'])==len(a['keys'])]
    return dict(i=i,rank=a['rank'],notes=len(a['keys']),span=p.b-p.a,call=onset,
        positions=len(pool),count=len(other),alternatives=len(candidates),
        exact=len(exact),family=len(same),size=len(length),w=w,at=p.a)
def trial():
    spec=run.init('107')
    import reader,voice12,voice15,keyaudit
    mass=voice15.Player.mass13
    real=voice12.Player.perform_choice
    def see(p,i,m,cands):
        p.check109=cands,i
        return mass(p,i,m,cands)
    def play(p,i,c,events):
        info=offer(p,i,c,events)
        if info:p.log[-1]['meter109']=info
        calls['eligible']+=bool(info);calls['tries']+=1
        return real(p,i,c,events)
    records=[];calls=Counter()
    for name,cfg in cases():
        if cfg['style']!='air':continue
        with patch.object(voice15.Player,'mass13',see),patch.object(voice12.Player,'perform_choice',play):
            p=reader.chains(**cfg)
        raw=reader.verified24(p)
        ns,tempo,ppq=keyaudit.decode(raw)
        sound=[(a,b,m)for a,b,m,h in ns if h==2]
        clock=keyaudit.clock(tempo)
        found=[]
        for row in p['voicelines']:
            info=row.get('meter109')
            if not info:continue
            x,w=info['at'],info['w']
            span=(clock(x+w)-clock(x))/960000
            heard=pulse.hear(sound,x,w,w*60/span)[0]
            found.append(dict(**info,landed=row.get('type')=='diminution',heard=heard))
        records.append(dict(case=name,seed=cfg['seed'],meter=cfg['meter'],sha=p['round024']['sha256'],
            divisions=sum(z.get('type')=='diminution'for z in p['voicelines']),sites=found))
        if len(records)%24==0:print(len(records),calls,flush=True)
    out=dict(source=spec['after_sha256'],calls=calls,records=records)
    run.write(L/'details.json.gz',out)
    report(out)
def report(out):
    totals={}
    for row in out['records']:
        for sig in ('all',row['meter']):
            b=totals.setdefault(sig,Counter())
            b['divisions']+=row['divisions'];b['readings']+=1
            for s in row['sites']:
                b['asked']+=1
                if not s['landed']:continue
                b['played']+=1
                b['match']+=s['call']==s['heard']
                for k in ('alternatives','exact','family','size'):b[k]+=int(s[k]>0)
    print(totals['all'])
    (D/'counts.json').write_text(json.dumps(dict(source=out['source'],attempts=out['calls'],
        counts=totals,proof=pan.fp(out['records'])),indent=1)+'\n')
if __name__=='__main__':trial()

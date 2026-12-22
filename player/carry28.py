"""Sustain free common tones across a change of bass, using the mechanically verified current hand."""
from functools import lru_cache
import json
from pathlib import Path
import numpy as np
import boundary28 as model

MODES=('trace','clock','score','current','recent','independent','memory','habit','no_old')
SEC=960_000_000

@lru_cache(None)
def weights():
    return json.loads(Path('models/boundary28.json').read_text())

def observation(p,i):
    env=p.env;kb=p.kb;s=env.sl[i];a=p.a;b=p.b
    j=s.event
    if j+1>=len(env.score):return
    item,nxt=env.score[j:j+2]
    if item['multi'] or nxt['multi']:return
    length=kb.sec(b-a)
    if not .24<=length<=4.:return
    t=kb.abs(a)
    notes=[(n['m'],(n['onset']-t)/SEC,(n['off']-t)/SEC) for n in kb.notes
           if n['hand']=='R' and n['off']>t-model.VISIBLE*SEC]
    x=model.heard(item['b'],nxt['b'],item['parts'][0]['tones'],nxt['parts'][0]['tones'],
            item['d'],nxt['d'],item['accent'],nxt['accent'],length,notes)
    if x is None:return
    dawn=t+(kb.abs(b)-t)*model.POSITION
    owners={n['m']:n['a'] for n in kb.notes if n['hand']=='R'
            and n['m']in x['available']and n['onset']<=dawn<n['off']}
    if sorted(owners)!=x['available']:return
    return j,x,kb.abs(b),owners

def resolve(p):
    """Read the previous outcome from the keys that survived, never from the policy."""
    ticket=p.ticket28
    if ticket is None:return
    j,x,t,owners=ticket
    s=p.env.sl[p.log[-1]['slot']]
    if s.event!=j+1 or p.kb.abs(p.a)!=t:return
    window=min(.21,.45*x['span'],p.kb.sec(p.b-p.a)*.50)
    if window<.08:return
    cut=round(t+window*SEC)
    steady=t+round(min(.09,window)*SEC)
    held=[]
    for m,a in owners.items():
        notes=[n for n in p.kb.notes if n['m']==m and n['hand']=='R' and
               n['a']>=a and n['onset']<=cut]
        if not notes or notes[0]['a']!=a:return
        u=notes[0]['off']
        if u>=steady:held.append(m)
        elif len(notes)==1 and u>=t-.025*SEC:return
    return model.summary(j,x,held)

def history(p):
    result=resolve(p)
    return p.history28 if result is None else (p.history28+(result,))[-10:]

def commit(p,i):
    heard=history(p)
    p.history28=heard
    p.ticket28=observation(p,i)
    if 'carry28'in p.log[-1]:
        row=p.log[-1]['carry28']
        row['at_edge']=sorted(n['m'] for n in p.kb.notes if n['hand']=='R'
                        and n['m']in row['free']and n['u']==p.b)
        row['history_verified']=list(heard)==row['before']

def free_keys(p,i,x,owners):
    e=p.env;kb=p.kb;a=p.a;b=p.b
    s,t=e.sl[i:i+2];following=set(e.path[i+1]);row=p.log[-1]
    # Do not rephrase a prescribed preparation, cadence, measured
    # sixth, moving figure or note with an earlier mechanical order.
    if (s.b==t.b or i in p.early15 or i in p.deny15 or row.get('simplified')
            or row['action']=='bind' or row.get('prior') or getattr(s,'sixth19',None)
            or e.path[i]==e.path[i+1] or getattr(s,'approach',None)
            or getattr(s,'hemi',0) or getattr(t,'arrival',None)):return {}
    protected=e.carry[i]|e.leave[i]|e.enter[i+1]
    if t.event in e.extra:protected=protected|{t.b+12}
    keys={}
    for m,start in owners.items():
        if m in protected or m not in following or (i,start,m) in p.order15:continue
        if any(r[0]==m and r[1]==start for k in ('lifts15','earlier15','approach_release')
               for r in row.get(k,())):continue
        n=kb.keys.get(m)
        if not n or n['a']!=start or n['hand']!='R':continue
        if n['kind']not in ('spread','place','resolution','support'):continue
        if n['u']>b or n['u']<a+.76*(b-a) or b-start<kb.ticks(.205):continue
        if any(k['m']==m and k['a']>start for k in kb.notes):continue
        keys[m]=n
    return keys

def project(raw,options,subset):
    """Marginalize over ineligible pitches. Key order is always low to high."""
    codes=[options.index(k) for k in subset]
    mass=np.zeros(1<<len(codes))
    for a,p in enumerate(raw):
        mass[sum(((a>>j)&1)<<h for h,j in enumerate(codes))]+=p
    return mass/mass.sum()

def decide(p,i):
    ticket=observation(p,i)
    if ticket is None:return
    j,x,t,owners=ticket
    free=free_keys(p,i,x,owners)
    if not free:return
    ks=sorted(free);prior=history(p)
    visible=prior
    if p.carry28=='no_old':
        visible=tuple(q for q in visible if j-q[0]<=2)
    if i in p.mask28:
        target=p.mask28[i]
        if not j-target>2:raise ValueError('Use a join before the two preceding figures')
        visible=tuple(q for q in visible if q[0]!=target)
    mode='memory' if p.carry28 in ('trace','no_old') else p.carry28
    raw=model.law(weights()[mode],x,j,visible)
    mass=project(raw,x['available'],ks)
    draw=float(np.random.default_rng([p.seed,i,28281]).random())
    chosen=min(len(mass)-1,int(np.searchsorted(np.cumsum(mass),draw)))
    keep=model.members(chosen,ks)
    # Both release classes had a median anticipatory lift of 144 ms in the
    # training split. Bound it by the written value and preserve all shorter
    # existing gates when the decision already agrees.
    gap=min(p.kb.ticks(.144),round(.20*(p.b-p.a)))
    original={m:n['u'] for m,n in free.items()}
    if p.carry28!='trace':
        for m,n in free.items():
            if (m in keep)==(n['u']==p.b):continue
            new=p.b if m in keep else p.b-gap
            assert new>p.a and new-n['a']>=p.kb.ticks(.105)
            n.update(u=new,off=p.kb.abs(new))
    # Do not let a proposed extension trigger an earlier repair on a
    # different voice. Release all changes to this grip if it cannot play.
    requested=[free[k]['u']for k in ks]
    rejected=False
    if any(original[m]!=n['u']for m,n in free.items()):
        import substitution15
        from voice15 import parts
        notes=parts(p.kb.notes)
        # Mirror the reader's reservation of the next obligatory entry.
        # A guard is not a performed observation.
        entering=set(p.env.enter[i+1]);tied=p.env.carry[i+1]
        if p.due:entering.add(p.due[1])
        stop=p.b+p.kb.ticks(.075)
        if entering or tied:
            notes=[(a,stop if h==2 and b==p.b and m in tied else b,m,h)
                   for a,b,m,h in notes]+[(p.b,stop,m,2)for m in entering]
        trial=substitution15.solve(notes,p.tempo15,960)
        if not trial['passed']:
            for m,n in free.items():
                n.update(u=original[m],off=p.kb.abs(original[m]))
            rejected=True
    p.log[-1]['carry28']=dict(index=j,slot=i,free=ks,before=list(prior),visible=list(visible),
        attempted=requested,refused=rejected,
        x=x,raw=raw.tolist(),mass=mass.tolist(),draw=draw,keep=keep,
        original=[original[k]for k in ks],requested=[free[k]['u']for k in ks],edge=p.b)

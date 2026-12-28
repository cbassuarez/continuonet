"""One choice over the issued arpeggio, rehearsed only on an ordinary keyboard reading."""
from contextvars import ContextVar
from contextlib import contextmanager
from . import stroke164
from r029.join29 import require

_plan=ContextVar('answer164',default={})

@contextmanager
def rehearse(request,p):
    from r069 import plan69
    token=_plan.set(request)
    clock=tuple(z['mpb']for z in p['trajectory'])
    earlier=plan69.choice.set(dict(plan69.choice.get(),bassClock=clock))
    try:yield
    finally:
        plan69.choice.reset(earlier)
        _plan.reset(token)

def passages(p,roll):
    if not roll or roll['mode']!='wave' or p['instrument']!='harpsichord':return
    if p['round024']['florid']<=0:return
    from r064 import guide64
    import keyaudit,reader
    full,tempo,_=keyaudit.decode(reader.verified54(p))
    now=keyaudit.clock(tempo)
    options=[]
    known=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        f=v.get('flow54')
        if not f:continue
        a,b=round(960*s['t']),round(960*(s['t']+s['d']))
        k=s['event']
        if f.get('brush69'):
            known.append((k,now(f['times'][f['brush69']['index']])))
            continue
        keys=s['voicing'];mpb=now(a+1)-now(a)
        inside=[(t,u,m)for t,u,m,h in full if h==2 and a<=t<b]
        held={n['tick']for n in p['fingering']['assignments']if n['track']==2 and 'transfer'in n and a<=n['tick']<b}
        for w in stroke164.available(f,keys,mpb,a,b):
            j,n,side=w
            if held.intersection(f['times'][j:j+n]):continue
            trial=stroke164.propose(p['seed'],k,f,w,keys,mpb,inside,a,b)
            if not trial:continue
            q,raw=trial
            if guide64.voices([z+('R','tremolo',True)for z in raw],keys,a,b)!=f['parts64']:continue
            onset=now(f['times'][j])
            # Favor a long stable hand and a stroke that belongs to the existing contour.
            shape=f['pitches']
            lead=q['pitches']
            same=sum(shape[d]==lead[d]for d in range(j,j+3))
            repeat=sum(shape[r]==shape[r-4]for r in range(max(j-5,4),j+n))
            score=(same*.52+repeat*.11+.4*(n==9)+min(.85,len(shape)*.01))
            options.append((score,k,onset,i,w))
    def separated(item,other):
        return abs(item[1]-other[0])>=2 and abs(item[2]-other[1])>=3.5*960000000
    usable=[x for x in options if all(separated(x,pair)for pair in known)]
    if not usable:return
    first=max(usable)
    if not known:
        peers=[(x,y)for x in usable for y in usable if x[1]<y[1]and separated(x,y[1:3])]
        if peers:
            def weight(pair):
                x,y=pair
                return x[0]+y[0]+.6*(x[4][1]!=y[4][1])+.35*(x[4][2]!=y[4][2])
            x,y=max(peers,key=weight)
            yield {x[3]:x[4],y[3]:y[4]}
    yield {first[3]:first[4]}

def place(p,i,bass,keys,f,part):
    w=_plan.get().get(i)
    if w is None or w not in stroke164.available(f,keys,p.kb.mpb,p.a,p.b):return part
    from r064 import guide64
    from r063.motor63 import clear_bass
    import grips04
    s=p.env.sl[i]
    old=[(t,u,m)for t,u,m,*_ in part]
    proposal=stroke164.propose(p.env.seed,s.event,f,w,keys,p.kb.mpb,old,p.a,p.b)
    if not proposal:return part
    edited,raw=proposal
    oldKind={(t,m):(hand,kind,needed)for t,u,m,hand,kind,needed in part}
    trial=[(t,u,m,*oldKind.get((t,m),('R','tremolo',True)))for t,u,m in raw]
    if guide64.voices(trial,keys,p.a,p.b)!=f['parts64']:return part
    if not clear_bass(p,i,trial)or not grips04.feasible(p,i,bass+trial):return part
    f.update(edited)
    return trial

def preserve(old,trial,request,details,marks):
    """All old grips remain, with exactly the planned change in the number of simultaneous strikes."""
    from r155 import move155
    import reader,keyaudit
    first=move155.parts(old);next_=move155.parts(trial)
    require(first.keys()==next_.keys()and request.keys()<=first.keys(),'missing chosen response')
    require(all(old[x]==trial[x] for x in ('expanded','key','seed','registration','bass','structure')),'displaced hand')
    def fixed(d):
        return dict(d,roll={k:v for k,v in d['roll'].items()if k not in ('gaps','groups','joined')})
    require(fixed(details)==fixed(marks),'lost earlier articulation')
    blocks=2*sum(w[1]==9 for w in request.values())
    require(marks['roll']['groups']==details['roll']['groups']-blocks and
            marks['roll']['joined']==details['roll']['joined']+blocks,'unaccounted group size')
    prior,t,u=keyaudit.decode(reader.verified54(old))
    later,clock,ppq=keyaudit.decode(reader.verified54(trial))
    require(t==clock and u==ppq and len(prior)==len(later),'changed gesture clock or number of notes')
    cut=[]
    for i,f in next_.items():
        if i not in request:
            require(first[i]==f,'displaced another sweep')
            continue
        w=request[i]
        require(f.get('reply164',{}).get('window')==w,'missing return')
        prev=stroke164.undo(f,old['structure'][i]['voicing'])
        require(prev==first[i],'unrelated return')
        j,n,side=w
        lo,hi=prev['times'][j],prev['times'][j+n-1]
        require(sorted((t,u,m)for t,u,m,h in prior if h==2 and lo<=t<=hi)==
                sorted(stroke164.original(prev,j,n,old['trajectory'][old['structure'][i]['event']]['mpb'])),'displaced older note')
        cut.append((lo,hi))
    def keep(at,h):return h!=2 or not any(x<=at<=y for x,y in cut)
    def exterior(ns):return sorted(z for z in ns if keep(z[0],z[3]))
    require(exterior(prior)==exterior(later),'unrelated notes changed')
    def held(piece):
        return sorted(((r['tick'],r['track'],r['pitch']),r)for r in piece['fingering']['assignments']
                      if keep(r['tick'],r['track']))
    require(held(old)==held(trial),'changed fingers beyond sweep')

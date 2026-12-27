"""Plan the step into the fifth inside the same cadence and finger search."""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch
from hashlib import sha256
import cadence9,keyaudit,legacy06,play,voice15
from r022.cadence import worker,policy
from r024.fixed24 import constrain

def need(p,message):
    if not p:raise ValueError(message)

def places(base,approach):
    targets={}
    for r in base['cadential'].get('cadences',()):
        if r['kind']!='phrygian':continue
        i=r['approach']
        a,b=base['structure'][i:i+2]
        if not approach(SimpleNamespace(**a,phrygian=b['b']%12),SimpleNamespace(**b)):continue
        x,y=round(960*a['t']),round(960*b['t'])
        hits=[q['pitch'] for q in base['fingering']['assignments']
              if q['track']==2 and q['tick']<y and q['end']>x and q['pitch']%12==a['b']%12]
        if hits:targets[i]=dict(slot=i,start=x,join=y,low=a['b'],hits=hits)
    return targets

def choose(r,i,protect,rank,binding=None):
    e=r.env
    a,b=e.sl[i:i+2]
    u,v=e.path[i:i+2]
    layers,edges,_=e.graph
    right=layers[i+1].index(v)
    original=cadence9.motions(a,b,u,v)
    def score(g):
        mass=edges[i][layers[i].index(g),right]
        if i:mass*=edges[i-1][layers[i-1].index(e.path[i-1]),layers[i].index(g)]
        return (int(g!=u),-len(set(g)&set(u)),sum(abs(x-y)for x,y in zip(g,u)),-mass,g)
    import sixth19
    if rank==1:
        # The existing sixth vocabulary can let two lines meet on a key.
        # A shared unison is played and audited as one physical key.
        use=[g for g in sixth19.unisons(a,()) if min(g)>a.b+12*int(a.event in e.extra)]
        order=lambda g:(-len(set(g)&set(u)),sum(abs(x-y)for x,y in zip(g,u)),g)
    else:
        use=layers[i];order=score
    legal=[]
    for g in sorted(use,key=order):
        if any(m%12==a.b%12 for m in g):continue
        if binding is not None and g[binding[0]]!=binding[1]:continue
        steps=cadence9.motions(a,b,g,v)
        if not steps or not set(original)<=set(steps):continue
        trial=e.path[:i]+[g]+e.path[i+1:]
        enter,leave,carry,cp=protect(e.sl,trial)
        if cp['parallels'] or cp['unprepared'] or any(z[-1] is None for z in cp['required_motion']):continue
        if not enter[i]<=e.enter[i] or carry[i]!=e.carry[i] or (i and leave[i-1]!=e.leave[i-1]):continue
        # protect() computes structural commitments. An ornament from the
        # previous event can independently require this exact voice to arrive.
        bound=e.enter[i]-enter[i]
        if any(m in bound and g[j]!=m for j,m in enumerate(u)) or not bound<=set(g):continue
        enter[i].update(bound)
        legal.append((g,enter,leave,carry))
    need(bool(legal),'no free inversion')
    g,enter,leave,carry=legal[0]
    e.path[i]=g
    for j in range(i,i+2):
        e.enter[j],e.leave[j],e.carry[j]=enter[j],leave[j],carry[j]
    return dict(earlier=u,now=g,choices=len(legal))

@contextmanager
def move(targets,base,log,rank):
    import voice11
    old=voice11.Player.ending
    propose=voice11.Player.arrange
    def turn(r,i,*args,**kw):
        # The pickup is still a proposal. Its last note has not sounded.
        events=propose(r,i,*args,**kw)
        if i+1 not in targets or rank!=2 or not r.due:return events
        voice,due=r.due
        s=r.env.sl[i+1];row=r.log[-1]
        if due%12!=s.b%12 or row['action']!='bind' or row.get('type')!='line':return events
        steps=row['steps'];notes=row['keys']
        if (len(notes)!=3 or notes[-1]!=due or not abs(notes[0]-notes[1])in(1,2)
                or notes[0]!=r.env.path[i][voice] or steps[0]!=0 or abs(steps[1])!=1):return events
        goal=notes[0]
        info=choose(r,i+1,play.protect,1,(voice,goal))
        info.update(redirect=[due,goal],voice=voice)
        log[i+1]=info
        steps=tuple(steps[:-1])+(0,)
        row['steps']=steps
        row['keys']=tuple(notes[:-1])+(goal,)
        row['type']=row['family']='neighbor'
        row['timing']=dict(row['timing'],steps=list(steps))
        r.due=(voice,goal)
        return events
    def preserve(r,i,protect,response):
        if i-1 in targets and rank in (1,2):
            r.log[-1]['settled80']=True
            return
        return old(r,i,protect,response)
    start=voice15.Player.prepare
    finger=voice15.Player.finger
    notes=base['fingering']['assignments']
    cut=min(targets.values(),key=lambda r:r['start'])['start']
    def lifts(r,i):
        if i not in targets and not (rank==2 and i+1 in targets):return finger(r,i)
        # Supply exactly the old lift of a preceding touch. The normal
        # finger solver checks promised releases and protects held notes.
        orders={(i,n['tick'],n['pitch']):n['end']for n in notes if n['track']==2
            and n['tick']<cut and r.a<n['end']<r.b}
        with patch.object(r,'order15',{**r.order15,**orders}):return finger(r,i)
    blocked=cadence9.excluded
    perform=play.perform
    pinned={(r['tick'],r['pitch']):r['end'] for r in base['fingering']['assignments'] if r['track']==0}
    def match(*args,**kw):
        return perform(*args,**dict(kw,bass34=pinned))
    def shape(r,i,protect):
        start(r,i,protect)
        if i in targets:
            s=r.env.sl[i]
            need(s.b==targets[i]['low'],'changed target')
            s.depart80=True
            if rank!=2:log[i]=choose(r,i,protect,rank)
    def omit(s):
        return blocked(s)|({s.b%12} if getattr(s,'depart80',False)else set())
    with patch.object(voice11.Player,'arrange',turn),patch.object(voice11.Player,'ending',preserve),patch.object(voice15.Player,'finger',lifts),patch.object(voice15.Player,'prepare',shape),patch.object(cadence9,'excluded',omit),patch.object(play,'perform',match):
        yield

def verify(base,candidate,targets,approach,marked,rank):
    import substitution15
    before=keyaudit.decode(legacy06.encode(base))
    after=keyaudit.decode(legacy06.encode(candidate))
    need(not places(candidate,approach),'departing pitch')
    cut=min(t['start']for t in targets.values())
    if rank==2:
        j=min(targets)-1
        original,final=(p['voicelines'][j] for p in (base,candidate))
        need(all(n['action']=='bind'for n in (original,final))and original['rank']==final['rank']
            and final['keys'][:-1]==original['keys'][:-1]and final['onsets']==original['onsets'],'different lead')
    need(before[1:]==after[1:],'clock')
    for k in ('seed','key','expanded','bass','registration','meter','instrument'):
        need(base[k]==candidate[k],k)
    def prefix(raw):return [r for r in raw[0]if r[0]<cut or r[3]!=2]
    need([r for r in before[0] if r[3]!=2]==[r for r in after[0] if r[3]!=2],'bass hand')
    need(prefix(before)==prefix(after),'prefix')
    for i,(s,t)in enumerate(zip(base['structure'],candidate['structure'],strict=True)):
        need(s==t or (i in targets and dict(s,voicing=t['voicing'])==t),'other grip')
    for i,r in targets.items():
        t=r['join'];root=(r['low']-1)%12
        need(any(n%12==(root-2)%12 and h==2 and y==t and
                 any(h2==2 and a==t and m==n+2 for a,u,m,h2 in after[0])
                 for x,y,n,h in after[0]),'upper step')
    need(base['counterpoint']['required_motion']==candidate['counterpoint']['required_motion'],'counterpoint')
    reports=policy.inspect(candidate,marked)
    need(not any(q['faults'] for q in reports),'cadence')
    state=constrain(base,candidate,after,cut)
    need(state and substitution15.verify(*after,state['assignments']),'fixed fingers')
    candidate['fingering']=state
    return reports

def retry(base,job,respond,marked,record,approach,depth=1):
    targets=places(base,approach)
    if not targets:return base
    reasons=[]
    info=record['sixth80']=dict(targets=list(targets.values()),declines=reasons)
    for j in range(depth):
        if j==2:
            from r043 import rehearse43
            if not rehearse43.fresh() or min(targets)==0:continue
        log={};additional=[]
        try:
            with worker._install('learned',marked,additional,base), move(targets,base,log,j):
                other=respond(job)
            need(log.keys()==targets.keys(),'missing attempt')
            reports=verify(base,other,targets,approach,marked,j)
        except (ValueError,legacy06.Rejected,AssertionError)as exc:
            reasons.append([str(exc)[:170],list(log.values())])
            continue
        stamp=sha256(legacy06.encode(other)).hexdigest()
        info.update(rank=j,decision=list(log.values()),offered=additional,selected=stamp)
        record.update(changed=stamp!=record['reference'],approaches=reports)
        return other
    return base

"""Propose one safer right-hand passage at a declared or written boundary.

Run in the original reader lock after cadence and explicit clause handling,
before removing round022. No change to the baseline object.
"""
import fingers15
import keyaudit
import legacy06
import substitution15
from r024.physical import physical24
from r027.travel import wait27

UNIT=960000
RESERVE=10*UNIT
MAX_STATES=2048
MAX_STEPS=80000


class Limited(Exception):
    """A bounded search cannot justify a timing fallback."""


def returns(p):
    """Complete repeated statements only. A finish can reuse local indices."""
    slots=p['structure']
    starts=[i for i,s in enumerate(slots) if i==0 or s['cycle']!=slots[i-1]['cycle']]
    if len(starts)<2:
        return []
    width=starts[1]
    if slots[width]['event']<3:
        return []
    keys=('b','d','text','pcs','part','role','beat')
    return [slots[i]['event'] for i in starts[1:] if i+width<=len(slots) and all(
        slots[i+j]['cycle']==slots[i]['cycle'] and all(slots[i+j][k]==slots[j][k] for k in keys)
        for j in range(width))]


def segments(source):
    return sorted((s['tick'],s['end'],n['pitch'],n['event'],n['action'],s['finger'])
                  for n in source['contacts'] if n['track']==2 for s in n['segments'])


def clearance(d,f,g,gap,interval,travel):
    """Same-finger flight and attack separation, or released-finger crossing."""
    if f==g:
        return min(gap-(24+travel)*UNIT,interval-120*UNIT)
    low,high=sorted((f,g))
    span=d if f<g else -d
    cross=(0,0,5,4,3,1)[high] if low==1 else 2
    excess=max(0,-cross-span,span-fingers15.MAX[low][high]-1)
    return gap-8*excess*UNIT if excess else None


def slack(d,f,g):
    low,high=sorted((f,g))
    return min(abs(d)-(2 if (low,high)==(2,5) else 1),fingers15.MAX[low][high]-abs(d))


def table(first,second,time,target,required,floors):
    """None forbids an assignment. Otherwise use the native pair cost."""
    x,y,m,i,_,a=first
    z,_,n,j,_,b=second
    d=n-m
    gap=time(z)-time(y)
    if gap<0:
        native=fingers15._overlap(d)
        threshold=min(1,slack(d,a,b))
        def cost(f,g):
            value=native[f][g]
            if value<0 or slack(d,f,g)<threshold:
                return None
            return value
    else:
        interval=time(z)-time(x)
        travel=abs(fingers15.pos(m)-fingers15.pos(n))
        prior=clearance(d,a,b,gap,interval,travel)
        # Preserve the same R024 clearance floor at every later join. Inside
        # a gesture, retain the reserve of each originally tight contact pair.
        if i<target==j:
            threshold=required
        elif i<j and j>target:
            threshold=floors[j]
        else:
            threshold=min(RESERVE,prior) if prior is not None else RESERVE
        def cost(f,g):
            margin=clearance(d,f,g,gap,interval,travel)
            if margin is not None and margin<threshold:
                return None
            return 3*int(d!=0) if f==g else int(d*(g-f)<=0)
    return cost


def assign(source,seq,time,target,mutable,old):
    """Frontier DP over mutable contacts. Fold immutable neighbours into unary costs."""
    required=round(old*UNIT)+RESERVE
    floors={j['event']:min(RESERVE,round(j['R']['min_margin_ms']*UNIT))
            if j['R']['min_margin_ms'] is not None else RESERVE for j in source['joins']}
    active=[j for j,r in enumerate(seq) if r[4] in mutable]
    ids={k:i for i,k in enumerate(active)}
    if not ids:
        return None
    unary=[]
    for k in active:
        *_,f=seq[k]
        q=seq[k][2]
        bias=(0,2,0,0,1,2) if q%12 in fingers15.BLACK else (0,0,0,0,1,1)
        unary.append({g:bias[g] for g in fingers15.FINGERS})
    links=[[] for _ in active]
    last=list(range(len(active)))
    # A 127-semitone crossing needs at most 1000 ms. Include the new reserve.
    for k in active:
        i=ids[k]
        a=seq[k]
        for l,b in enumerate(seq):
            if a[4]==b[4] or l<k and l in ids:
                continue
            x,y=(a,b) if k<l else (b,a)
            if time(y[0])-time(x[1])>1100*UNIT:
                continue
            price=table(x,y,time,target,required,floors)
            if l in ids:
                j=ids[l]
                links[j].append((i,price))
                last[i]=j
            else:
                for f in list(unary[i]):
                    cost=price(f,b[-1]) if k<l else price(b[-1],f)
                    if cost is None:
                        del unary[i][f]
                    else:
                        unary[i][f]+=cost
        if not unary[i]:
            return None
    live=[]
    states={(): (0,0,())}
    efforts=0
    for j,k in enumerate(active):
        keep=[u for u,h in enumerate(live) if last[h]>j]
        checks=[(live.index(h),fn) for h,fn in links[j]]
        future={}
        for key,(edits,total,path) in states.items():
            carried=tuple(key[u] for u in keep)
            for g,cost in unary[j].items():
                efforts+=1
                if efforts>MAX_STEPS:
                    raise Limited()
                for u,price in checks:
                    edge=price(key[u],g)
                    if edge is None:
                        break
                    cost+=edge
                else:
                    state=carried+(g,) if last[j]>j else carried
                    option=edits+int(g!=seq[k][-1]),total+cost,path+(g,)
                    if state not in future or option<future[state]:
                        future[state]=option
        if not future:
            return None
        if len(future)>MAX_STATES:
            raise Limited()
        live=[live[u] for u in keep]
        if last[j]>j:
            live.append(j)
        states=future
    count,_,path=states[()]
    if not count:
        return
    contacts=source['contacts']
    return {(contacts[q[4]]['tick'],q[2]):f
            for k,f in zip(active,path,strict=True) if (q:=seq[k])[-1]!=f}


def apply(base,decoded,source,changes,event,marks):
    rows=[]
    remaining=changes.copy()
    cut=source['joins'][event-1]['tick']
    for old in base['fingering']['assignments']:
        if old['hand']=='R' and (old['tick'],old['pitch']) in remaining:
            if old['tick']<cut or 'transfer' in old:
                raise ValueError('A previous attack or transfer was selected')
            old=dict(old,finger=remaining.pop((old['tick'],old['pitch'])))
        rows.append(old)
    if remaining or not substitution15.verify(*decoded,rows):
        raise ValueError('Invalid finger sequence')
    p=dict(base,fingering=dict(base['fingering'],assignments=rows),round022=base['round022'].copy())
    if legacy06.encode(p)!=legacy06.encode(base):
        raise ValueError('Changed a note')
    candidate=physical24.analyze(p,decoded,clauses=marks)
    verify(source,candidate,event)
    return p,candidate


def verify(source,candidate,event):
    guard=physical24.guard(source,candidate,event,strict=True)
    if not guard['passed'] or guard['lifts'] or candidate['summary']['unresolved_exact']:
        raise ValueError('Changed a commitment or resolution')
    for old,new in zip(source['joins'],candidate['joins'],strict=True):
        a,b=old['R']['min_margin_ms'],new['R']['min_margin_ms']
        if old['event']==event:
            if b is None or b+1.e-7<a+10:
                raise ValueError('No measured relief')
        elif b is not None and b+1.e-7<(10 if a is None else min(a,10)):
            raise ValueError('Spent a later tight margin')
        if old['L']!=new['L'] or old['R']['held']!=new['R']['held']:
            raise ValueError('Changed left hand or crossing note')


def fingers(base,decoded,source,event,marks):
    j=source['joins'][event-1]
    old=j['R']['min_margin_ms']
    if old is None or not 0<=old<10:
        return base,dict(status='no pressure')
    time=keyaudit.clock(decoded[1])
    seq=segments(source)
    early=time(j['tick'])+120*UNIT
    candidates=[r for r in source['contacts'] if r['hand']=='R' and not r['transfer']
                and r['tick']>=j['tick'] and (r['event']==event or
                (r['event']==event+1 and event+1 not in marks))]
    tried=[]
    previous=set()
    rejected=[]
    for name in ('entry','event','following'):
        mutable={r['action'] for r in candidates if name=='following' or
                 r['event']==event and (name=='event' or time(r['tick'])<early)}
        if mutable==previous:
            continue
        previous=mutable
        tried.append(name)
        try:
            edits=assign(source,seq,time,event,mutable,old)
            if not edits:
                continue
            p,candidate=apply(base,decoded,source,edits,event,marks)
        except Limited:
            return base,dict(status='bounded',tried=tried)
        except ValueError as exc:
            rejected.append(str(exc))
            continue
        after=candidate['joins'][event-1]['R']['min_margin_ms']
        return p,dict(status='fingers',range=name,tried=tried,margin_ms=[old,after],rejected=rejected,
                      edits=sorted((t,m,f) for (t,m),f in edits.items()))
    return base,dict(status='unverified' if rejected else 'fixed',tried=tried,rejected=rejected)


def plan(base,packet,respond,*,clauses=(),report=None,allow_wait=True):
    """At most one change. Try all tight starts in order before any wait."""
    trace=base.get('round022',{})
    if trace.get('mode')!='cadence' or 'wait27'in trace:
        return base
    returns_only=returns(base)
    marks=sorted(set(returns_only)|set(clauses))
    if not marks:
        return base
    decoded=keyaudit.decode(legacy06.encode(base))
    source=physical24.analyze(base,decoded,clauses=marks)
    if source['summary']['unresolved_exact'] or source['summary']['missing']:
        return base
    wait=False
    for event in marks:
        p,result=fingers(base,decoded,source,event,marks)
        result.update(event=event,kind='return' if event in returns_only else 'clause')
        if report is not None:
            report.append(result)
        if p is not base:
            p['round022']['hand28']=dict(result,source=trace['sha256'])
            return p
        if result['status'] in ('bounded','unverified'):
            return base
        if result['status']=='fixed' and not clauses and returns_only and event==returns_only[0]:
            wait=True
    if wait and allow_wait:
        log=[]
        p=wait27.plan(base,packet,respond,report=log)
        if p is not base:
            event=returns_only[0]
            try:
                after=physical24.analyze(p,keyaudit.decode(legacy06.encode(p)),clauses=marks)
                verify(source,after,event)
            except ValueError as exc:
                if report is not None:
                    report.append(dict(status='wait rejected',reason=str(exc)))
                return base
            result=dict(status='wait',event=event,kind='return',source=trace['sha256'],margin_ms=log[0]['margin_ms'])
            if report is not None:
                report.append(result)
            p['round022']['hand28']=result
            return p
        if log and report is not None:
            report.append(dict(status='wait rejected',reason=log[0]['reason']))
    return base

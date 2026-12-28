"""Solve a low supporting contact under an ordinary three-part attack.

Proposals run before the native keyboard commits. Only completely proved,
isolated gestures can replace a solved hand. No written bass movement.
"""
from . import inner_parts
from fingers15 import pos

def offer(p,i,original):
    e=p.env
    s=e.sl[i]
    g=tuple(e.path[i])
    if (i in p.omit or inner_parts.guarded(p,i) or p.log[i].get('action')!='base'
            or e.enter[i] or e.leave[i] or e.carry[i] or len(original) not in (3,4)):
        return
    t=round(s.t*960)
    end=p.bounds15[i]
    mpb=p.tempo15[s.event][1]
    def ticks(ms):return round(ms*960000/mpb)
    if end-t<ticks(360):return
    low=[o for o in original if o[3]=='L']
    upper=sorted((o for o in original if o[3]=='R'),key=lambda o:o[2])
    if (len(low)!=1 or low[0][4]!='bass' or low[0][0]!=t or low[0][2]!=s.b
        or not {o[2] for o in upper} <= set(g) or len({o[2] for o in upper})!=len(upper)
        or len({o[4]for o in upper})!=1):return
    family=upper[0][4]
    if family not in ('place','division','spread'):return
    carrier=g[0]
    split=carrier<=s.b+12
    if split:
        m=carrier
        if m<s.b+3 or len(upper)!=3:return
    else:
        # Open position: take only a literal fifth (or the root of a
        # first inversion) under the three voices. No borrowed pitch.
        degree=6 if s.role in ('6','63')else 5
        pc=s.degrees.get(degree)
        if pc is None or pc not in s.pcs or not any(q%12==pc for q in g):return
        m=s.b+(pc-s.b)%12
        if m-s.b not in (7,8,9) or m<46 or carrier-m<4:return
    # A wider bass-to-support reach and a larger incoming bass movement
    # allow a little more time before the new support. A close block
    # stays tighter than a spread. Keep the native direction and pulse.
    previous=e.sl[i-1].b if i else s.b
    reach=abs(pos(m)-pos(s.b))/10
    travel=min(7,abs(pos(previous)-pos(s.b))/10)
    step=round(7+1.9*reach+travel)
    base=t+ticks(step if family=='place' else step+9)
    if split:
        before=upper[0]
        a,u=before[:2]
        if u>end or a<t:return
        # Keep the original place in the sweep, including descending rolls.
        on=a+ticks(max(5,step//2))
        if family=='place':on=base
        if family!='place':
            later=[q[0] for q in upper[1:] if q[0]>a]
            if later:on=min(on,min(later)-1)
            if on-a<ticks(4):return
        if on==a:return
        upper=upper[1:]
    else:
        before=None
        on=base
        # For a broken chord, let the support arrive inside the first gap.
        if family=='division':
            times=sorted(o[0]for o in upper)
            on=max(on,min(t+ticks(100),times[0]+(times[1]-times[0])//3))
        u=min(t+round(.72*(end-t)),low[0][1]-ticks(28),end-ticks(100))
    contact=(on,u,m,'L','support',True)
    overlap=min(u,low[0][1],*(o[1]for o in upper))-max(on,*(o[0]for o in upper))
    if overlap<ticks(82):return
    return dict(source=family,split=split,prior=before,support=contact,grip=g,
                start=t,end=end,original=tuple(original),overlap=overlap)

def targets(p):
    request=inner_parts.request.get()
    e=p.env
    if (_rehearsal.get() is None or request is None or not e.guarded or p.without_time or not p.depth
        or p.kb.memory.feel=='straight' or len(p.tempo15)!=len(e.score)
        or len(p.log)!=len(e.sl) or getattr(e,'entrance152',None)
        or getattr(e,'retained143',None) or getattr(e,'space127',None)
        or hasattr(e,'targets169')or hasattr(e,'targets170')):return
    stop=request['keep']
    offered={}
    last=-2
    for i,events in getattr(p,'precommit_parts',{}).items():
        if i-last<2 or (stop is not None and e.sl[i].event>=stop-2):continue
        d=offer(p,i,events)
        if not d:continue
        if d['prior']:
            a,b,m=d['prior'][:3]
            if not any(n['m']==m and n['i']==i and n['a']==a and n['u']==b and n['hand']=='R'for n in p.kb.notes):continue
        offered[i]=d
        last=i
    return offered or None

def install(env,spec):
    env.shared_grip=spec

def propose(p,i,events):
    d=getattr(p.env,'shared_grip',{}).get(i)
    if not d or tuple(events)!=d['original'] or tuple(p.env.path[i])!=d['grip']:return events
    import grips04
    out=list(events)
    if d['prior']:out.remove(d['prior'])
    out.append(d['support'])
    if not grips04.feasible(p,i,out):return events
    p.log[-1]['shared_grip']=dict(source=d['source'],split=d['split'],support=d['support'][:3])
    return out

def preserves(old,new,spec,solved,check):
    from collections import Counter
    import substitution15
    from voice15 import parts
    a,b=old.right,new.right
    if (a.env.path!=b.env.path or a.deny15!=b.deny15 or a.early15!=b.early15
        or [r.get('action')for r in a.log]!=[r.get('action')for r in b.log]):return False
    def rows(kb):return Counter((n['a'],n['u'],n['m'],n['hand'],n['kind'],n['i'])for n in kb.notes)
    expected=rows(old)
    for i,d in spec.items():
        if 'shared_grip' not in b.log[i]:return False
        if d['prior']:
            k=(*d['prior'][:5],i)
            if expected[k]!=1:return False
            del expected[k]
        expected[(*d['support'][:5],i)]+=1
    if expected!=rows(new):return False
    if not substitution15.verify(parts(new.notes),b.tempo15,960,check['assignments']):return False
    _rehearsal.get()['used']=True
    return True

# The final bass ornament solver sees the actual new hand. If that changes
# any other stroke, the complete proposal must yield to the untouched reader.
from contextvars import ContextVar
from functools import wraps
_rehearsal=ContextVar('two_hand_proposal',default=None)

def isolated(original,offered):
    from collections import Counter
    import reader,keyaudit,substitution15
    for key in ('seed','structure','expanded','bass','instrument','meter','key'):
        if original[key]!=offered[key]:return False
    before,clock,ppq=keyaudit.decode(reader.verified24(original))
    decoded=keyaudit.decode(reader.verified24(offered))
    after,pulse,unit=decoded
    if (clock!=pulse or ppq!=unit or unit!=960
        or not substitution15.verify(*decoded,offered['fingering']['assignments'])
        or not keyaudit.scan(*decoded)['passed']):return False
    expected=Counter(before)
    used=False
    time=keyaudit.clock(clock)
    for i,row in enumerate(offered['voicelines']):
        d=row.get('shared_grip')
        if not d:continue
        s=offered['structure'][i]
        t=round(s['t']*unit)
        a,b,m=d['support']
        if not (t<=a<b<=round((s['t']+s['d'])*unit) and s['b']<m<=s['b']+12 and m%12 in s['pcs']):return False
        if d['split']:
            old=[z for z in before if t<=z[0]<b and z[1:]==(b,m,2)]
            if len(old)!=1 or old[0][0]==a:return False
            expected.subtract(old)
        expected[(a,b,m,1)]+=1
        # Actual bass + support and at least two upper contacts together
        # for 80ms. Finger identities already checked by the full solver.
        bass=next((u for x,u,k,h in after if x==t and k==s['b'] and h==0),None)
        if bass is None:return False
        right=[(x,u)for x,u,k,h in after if h==2 and k>m and x<b and u>a]
        if not any(time(min(b,bass,v,y))-time(max(a,u,x))>=80000*unit
                   for j,(u,v) in enumerate(right)for x,y in right[:j]):return False
        used=True
    return used and expected==Counter(after) and same_boundary(original,offered)

def same_boundary(original,offered):
    """A new digest names the actual hand. Preserve all outgoing obligations."""
    from r029 import join29
    import keyaudit
    first,second=[p['round024'].get('join29') for p in (original,offered)]
    if not first or not second:return first==second
    if any(first.get(k)!=second.get(k)for k in ('keep','before','pause_ms','resolved','edits')):return False
    keep=first['keep']
    if keep is None:return True
    cut=round(original['bass'][keep][1]*960)
    def preview(p):
        return [n for n in p['fingering']['assignments']if n['end']>cut]
    if preview(original)!=preview(offered):return False
    def exit_info(r):
        # Verify the new signed state rather than copying its predecessor.
        body=join29.state_of(r['after'])
        physical=body['physical']
        clock=keyaudit.clock(physical['tempo'])
        end=physical['cut']
        tail=[q for q in physical['rows']if clock(end)-clock(q['end'])<=1100*960000]
        return (body['last'],body['owed'],body['stages'],body['starts'],physical['tempo'],end,tail)
    return exit_info(first)==exit_info(second)

def checked(read):
    @wraps(read)
    def call(*args,**kw):
        # A live statement can use both hands only before its signed cut.
        # Never change an already scheduled contact or a projected part.
        if kw.get('projection')or _rehearsal.get()is not None:
            return read(*args,**kw)
        state={'used':False}
        token=_rehearsal.set(state)
        try:
            try:
                offered=read(*args,**kw)
            except (ValueError,AssertionError):
                if not state['used']:raise
                offered=None
        finally:
            _rehearsal.reset(token)
        if not state['used']:return offered
        original=read(*args,**kw)
        if offered is not None:
            try:
                if isolated(original,offered):return offered
            except (ValueError,AssertionError):pass
        return original
    return call

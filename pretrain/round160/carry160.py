"""Gather a changed turn into a chord on the existing fingers."""
from math import ceil
from contextlib import contextmanager
from contextvars import ContextVar
from r029.join29 import require
from r066 import hold66

_pending=ContextVar('carried160',default=None)

def openings(f,ends,mpb,start,stop):
    if not f.get('move155') or f.get('brush69'):return
    times=f['times'];pitches=f['pitches']
    avoid={t for t,m in f['extra62']}
    used={a for decision in f['ring66'] for a,*_ in decision.get('edits',[])}
    ceiling=round(93*960000/mpb)
    lift=ceil(56*960000/mpb)
    sustain=ceil(32*960000/mpb)
    last=-10
    for j in range(6,len(times)-4):
        if j-last<4:continue
        x,y,z=pitches[j-2:j+1]
        # Reserve a rising sweep for the recorded spread. Require
        # an actual change in this triple and three different degrees.
        if x<y<z or len({x%12,y%12,z%12})!=3 or max(x,y,z)-min(x,y,z)>12:continue
        if f['guide64'][j-2:j+1]==[x,y,z]:continue
        a,b,t=times[j-2:j+1]
        if a in used or avoid.intersection((a,b,t)):continue
        old=ends[a,x]
        if old!=a+round(f['gate']*(b-a))or old>=t+sustain:continue
        # No later arrival on any of the three keys until there is
        # room to lift. The other two fingers keep their own releases.
        next_at=next((s for s in times[j+1:-4]if s in avoid or
                    (s,x)in ends or (s,y)in ends or (s,z)in ends),times[-4])
        close=min(ends[b,y],ends[t,z],t+ceiling,next_at-lift)
        if close<t+sustain or close-old<ceil(16*960000/mpb):continue
        if hold66.occupies_anchor([(a,x,old,close)],start,stop):continue
        last=j
        yield [j,old,close]

def wishes(piece):
    from r155 import move155
    import reader,keyaudit
    notes,tempo,_=keyaudit.decode(reader.verified54(piece))
    clk=keyaudit.clock(tempo)
    ends={(t,m):u for t,u,m,h in notes if h==2}
    wants={}
    for i,f in move155.parts(piece).items():
        s=piece['structure'][i]
        a,b=round(s['t']*960),round((s['t']+s['d'])*960)
        edits=list(openings(f,ends,clk(a+1)-clk(a),a,b))
        if edits:wants[i]=edits
    return wants

@contextmanager
def plan(wants):
    token=_pending.set(wants)
    try:yield
    finally:_pending.reset(token)

def adjust(p,i,bass,keys,f,notes):
    wants=_pending.get()
    if not wants or i not in wants or not f.get('move155'):return notes
    from r064 import guide64
    from r063.motor63 import clear_bass
    import grips04
    ends={(a,m):b for a,b,m,*_ in notes}
    edits=list(openings(f,ends,p.kb.mpb,p.a,p.b))
    if edits!=wants[i]:return notes
    updates={f['times'][j-2]:close for j,_,close in edits}
    trial=[(a,updates.get(a,b),m,h,k,req)for a,b,m,h,k,req in notes]
    if guide64.voices(trial,keys,p.a,p.b)!=f['parts64']:return notes
    if not clear_bass(p,i,trial)or not grips04.feasible(p,i,bass+trial):return notes
    f['ring160']=edits
    return trial

def verify(f,ns,mpb,start,stop):
    if 'ring160'not in f:return {}
    marks=f['ring160']
    require(f.get('move155')and marks,'empty inflection')
    ends={(t,m):u for t,u,m,h in ns if h==2}
    reverse={}
    for j,old,close in marks:
        require(type(j)is int and 6<=j<len(f['times'])-4,'outside changed grip')
        k=f['times'][j-2],f['pitches'][j-2]
        require(k not in reverse and k[0]<old<close==ends.get(k),'lost extended key')
        ends[k]=old
        reverse[k]=old
    require(marks==list(openings(f,ends,mpb,start,stop)),'unplanned sounding turn')
    return reverse

def preserve(source,before,after,detail,marks):
    """Only the lengths of the selected keys may vary, even inside a roll."""
    from r155 import move155
    import reader,keyaudit
    require(marks==detail,'changed sectional response')
    move155.preserve(source,after,detail,marks)
    old=move155.parts(before)
    fresh=move155.parts(after)
    reverse={}
    for i,f in fresh.items():
        require(old[i]=={k:v for k,v in f.items()if k!='ring160'},'changed route')
        for j,u,b in f.get('ring160',[]):
            reverse[f['times'][j-2],f['pitches'][j-2]]=u
    require(reverse,'no additional support')
    ns,tempo,ppq=keyaudit.decode(reader.verified54(after))
    prior,t,p=keyaudit.decode(reader.verified54(before))
    restored=sorted((a,reverse.get((a,m),b)if h==2 else b,m,h)for a,b,m,h in ns)
    require((sorted(prior),t,p)==(restored,tempo,ppq),'changed unrelated releases')
    def hand(piece,replace):
        def key(r):
            a,m=r['tick'],r['pitch']
            u=replace.get((a,m),r['end'])if r['track']==2 else r['end']
            return a,m,u,r['hand'],r['track'],r['finger']
        return sorted(map(key,piece['fingering']['assignments']))
    require(hand(before,{})==hand(after,reverse),'changed finger on a carried turn')

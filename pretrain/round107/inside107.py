"""Continue a section through an occupied grip. Never release its fixed part."""
import itertools
from r029.join29 import require
from r054 import flow54
from r063 import motor63
# These keys may take several attacks inside a single already chosen sounding interval.
HOSTS=('place','spread','division','diminution','voice')

def room(p,i,events):
    e,k=p.env,p.kb
    s=e.sl[i]
    if (s.role not in ('_','53','6') or s.part or i in p.omit or i+1>=len(e.sl)
            or getattr(s,'to_end',False) or getattr(s,'hemi',0)
            or getattr(s,'arrival','')=='phrygian' or getattr(s,'sixth19',None)
            or k.sec(p.b-p.a)<.75 or p.hold_bass_run(i)):return
    # Preserve every arriving, leaving and previously sounding note, including
    # a named destination of an ornament even when it would otherwise be free.
    line=p.log[-1]
    fixed=e.enter[i]|e.leave[i]|e.carry[i]|e.carry[i+1]
    if line.get('prior'):fixed=fixed|{line['prior'][-1]}
    fixed=fixed|{n['m']for n in p.held if n['u']>p.a}
    available={}
    attacks=[]
    for j,(a,u,m,h,g,_)in enumerate(events):
        if h!='R':continue
        attacks.append(a)
        if (g.partition('-')[0] in HOSTS and m in e.path[i]and m not in fixed and a-p.a<=k.ticks(.092)
                and k.sec(u-a)>=.55):available[m]=j
    if len(available)<2:return
    start=max(r for r in attacks if r-p.a<=k.ticks(.092))
    stop=min([p.b,*[r for r in attacks if r>start],
              *[events[j][1]for j in available.values()]])
    if k.sec(stop-start)<.54:return
    return available,sorted(fixed),start,stop

def clock(p,i,plan,first,stop):
    """New contacts in seconds after the opening chord, with time for a re-grip."""
    kb=p.kb
    trail=[];at=first;times=[]
    while at<stop:
        gap=motor63.gap(p.env.seed,i,plan['mode'],len(times),trail,kb.sec(at-first))
        t=at+kb.ticks(max(.081 if not times else 0.,gap))
        if kb.sec(stop-t)<.109:break
        times.append(t)
        trail=(trail+[kb.sec(t-at)])[-3:]
        at=t
    return times

def palettes(p,i,free,events):
    """Try a displaced octave of a free part, then the original two keys alone."""
    keys=tuple(sorted(free))
    if len(keys)==3:
        yield keys
        return
    grip=p.env.path[i]
    occupied=set(grip)|{m for _,_,m,*_ in events}
    for m in keys:
        if (m-p.env.sl[i].b)%12 not in (0,7):continue
        for q in (m+12,m-12):
            if (q in occupied or not max(48,p.env.sl[i].b+3)<=q<=84 or
                max(q,max(grip))-min(q,min(grip))>12 or q==p.env.sl[i+1].b):continue
            yield tuple(sorted((*keys,q)))
    yield keys

def words(keys,mode,free,n):
    if len(keys)==2:cycles=(keys,)
    else:
        a,b,c=keys
        # A circling figure can pass behind the held finger in the other direction.
        if mode=='circle':cycles=(keys,keys[::-1])
        elif mode=='fan':cycles=((a,b,c,a,c,b),(c,b,a,c,a,b))
        else:cycles=((a,b,c,b),(c,b,a,b),(b,a,b,c),(b,c,b,a))
    done=set()
    for cycle in cycles:
        for k in range(len(cycle)):
            seq=tuple(itertools.islice(itertools.cycle(cycle[k:]+cycle[:k]),n))
            if (seq in done or set(seq)!=set(keys)or not set(free)<=set(seq[-4:])):continue
            done.add(seq)
            yield seq

def fit(p,i,events,indices,notes,first,stop):
    kb=p.kb
    out=events.copy()
    added=[]
    for j,(t,m)in enumerate(notes):
        old=indices.get(m)
        nxt=next((a for a,n in notes[j+1:]if n==m),None)
        if nxt is not None and kb.sec(nxt-t)<.149:return
        if old is not None and all(x!=m for _,x in notes[:j]):
            a,u,_,h,g,r=events[old]
            if kb.sec(t-a)<.150:return
            out[old]=(a,min(t-kb.ticks(.055),first+kb.ticks(.182)),m,h,g,r)
            if kb.sec(out[old][1]-a)<.044:return
        if old is not None and nxt is None:
            off=events[old][1]
        else:
            step=notes[j+1][0]-t if j+1<len(notes)else stop-t
            off=min(t+round(1.62*step),(nxt or stop)-kb.ticks(.055))
        if kb.sec(off-t)<.038:return
        added.append((t,off,m,'R','tremolo',True))
    trial=out+added
    import grips04
    if not motor63.clear_bass(p,i,added) or not grips04.feasible(p,i,trial):return
    return trial

def play(p,i,events):
    intent,_=flow54.intent.get()
    if not intent or 'runs106'not in intent or intent.get('direct107'):return events
    s=p.env.sl[i]
    left,right=intent['section106']
    j=s.event
    if (not max(left,intent['event'])<=j<right or
          any(a<=j<b for a,b in intent['runs106']) or
          j>intent['runs106'][-1][1] or j+1==right):return events
    slot=room(p,i,events)
    if not slot:return events
    free,fixed,first,stop=slot
    # A free chord can carry the section. When there is a held part, hearing
    # its preparation matters more than starting the next stroke immediately.
    times=clock(p,i,intent,first,stop)
    if len(times)<5:return events
    for keys in palettes(p,i,free,events):
        for onset in (times,times[1:]):
            if len(onset)<5:continue
            for line in words(keys,intent['mode'],free,len(onset)):
                notes=list(zip(onset,line))
                actual=fit(p,i,events,free,notes,first,stop)
                if not actual:continue
                p.log[-1]['inside107']=dict(event=j,mode=intent['mode'],fixed=fixed,
                    start=first,stop=stop,steps=notes,
                    original=[events[k][:3]for k in free.values()],
                    held=[(a,b,m)for a,b,m,h,*_ in events if h=='R'and m in fixed])
                return actual
    return events

def verify(p,flow,ms,ns,physical):
    ids={(t,m):u for t,u,m,h in ns if h==2}
    moves=[]
    for v,s in zip(p['voicelines'],p['structure'],strict=True):
        part=v.get('inside107')
        if not part:continue
        require(flow and 'runs106'in flow and flow['mode']==part['mode'] and not v.get('flow54')
            and flow['section106'][0]<=s['event']<flow['section106'][1],'unassigned moving part')
        lines=part['steps']
        gaps=[ms(x,y)for (x,m),(y,n)in zip(lines,lines[1:])]
        require(len(lines)>=5 and min(gaps)>60 and max(gaps)<166 and
            all(x+y>=146 for x,y in zip(gaps,gaps[1:])),'uneven moving part')
        for t,m in lines:
            require(part['start']<t<part['stop'] and m not in part['fixed'] and m%12 in s['pcs']
                    and (t,m)in ids and ids[t,m]>t,'lost moving finger')
            if physical is not None:require((t,ids[t,m],m)in physical,'unheard moving finger')
        for a,u,m in part['held']:
            require(ids.get((a,m),-1)>=u and not any(a<t<u and q==m for t,q in ids),'released fixed finger')
        for a,u,m in part['original']:
            on=[t for t,x in lines if x==m]
            require(on and a<ids.get((a,m),-1)<on[0] and ids[on[-1],m]>=u,'lost outer edge')
        moves.append(dict(event=part['event'],slot=v['slot'],attacks=len(lines),
            fixed=part['fixed'],first=lines[0][0],last=lines[-1][0],span=ms(lines[0][0],lines[-1][0])))
    return moves

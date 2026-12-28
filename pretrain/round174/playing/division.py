"""A written subdivision decision for an already chosen native hand. No MIDI edits."""
from . import meter_fit as fit, shape172
from itertools import pairwise

def grid(gaps):
    # Exact binary values or written dotted values, allowing one tick rounding.
    return all(min(abs(g-(k*960*2.**n))for n in range(-6,4)for k in (1,3))<=1.1 for g in gaps)

def return_turn(ps):
    return (len(ps)==5 and ps[0]==ps[2]==ps[4] and
             (ps[1]-ps[0])*(ps[3]-ps[0])<0 and max(abs(p-ps[0])for p in ps)<=2)

def kind(sig,times,keys):
    n=len(times)-1
    if n<4 or n>12 or return_turn(keys[:n]):return
    gaps=[b-a for a,b in pairwise(times)]
    if min(gaps)<1 or grid(gaps):return
    # The three internal values of a compound pulse can each have three divisions.
    if n%3==0 and sig[0]in (6,9,12)and max(gaps)-min(gaps)<=2:return
    for den in (5,7,9,11):
        q=(times[-1]-times[0])/den
        if all(abs((t-times[0])/q-round((t-times[0])/q))*q<=2.01 for t in times):
            return den
    return n if n in (5,7,9)else None

def at_choice(p,i,c):
    from r122 import speak122
    z=speak122._request.get()
    e=p.env;s=e.sl[i]
    sig=e.tag.get('time_signature')
    if (not z or not sig or not e.guarded or e.organ or p.without_time or
        p.clock=='off' or p.kb.memory.feel=='straight' or not p.depth or
        i in z['fixed'] or i in p.omit or i in p.level or i in p.deny15 or
        i in p.forced or i in p.hide_rhythm or i in p.meter_mask or i in p.kb.cad.land or
        s.part or c['m'] in e.carry[i] or c.get('revive') or c.get('twice') or c['other']or
        getattr(s,'hemi',0) or getattr(s,'sixth19',None) or
        z['keep']is not None and s.event>=z['keep']):return
    t=[p.a+round(c['skip']*960),*c['attack'][1:]]
    if not c['bind']:t.append(p.b)
    key=kind(sig,t,c['keys'])
    # Five nearly identical values already have an established grouped
    # treatment at voice15. Keep that choice and turn-specific interpretations.
    n=len(t)-1
    if n==5 and p.grouping15:
        import group15
        if group15.regular(t[:-1],t[-1]):return
    if not key:
        # The older player already uses its own learned splits for eighths
        # and sixteenths. Give a written thirty-second pair its own permission.
        if (p.kb.memory.feel!='inegal' or return_turn(c['keys'][:n]) or
            not 3<=n<=12 or not grid([v-u for u,v in pairwise(t)]) or
            not any(u-v==w-u==120 for v,u,w in zip(t,t[1:],t[2:]))):return
        key='pair'
    return dict(was=tuple(c['attack']),keys=tuple(c['keys']),carrier=key,bind=c['bind'],skip=c['skip'])

def offers(p,i,c):
    target=at_choice(p,i,c)
    if not target:return
    s=p.env.sl[i];sig=tuple(p.env.tag['time_signature']);skip=c['skip']
    d=s.d-skip;beat=(s.beat+skip)%p.env.meter
    sec=c['span']/s.d;ps=c['keys'];b=c['bind'];n=len(ps)-int(b)
    if target['carrier']=='pair':
        x=tuple((a-p.a)/960 for a in c['attack'])
        trace=[]
        shape172.shape(x,ps,meter=sig,bpm=60/sec,beat=s.beat,timing='inegal',
                       min_ms=84.,transfer=True,ppq=960,trace=trace)
        short=[r for r in trace if r['width']==.25]
        if short:
            yield dict(c,shaped=dict(target,rank=0,pairs=short,signature=sig))
        return
    for j,stamp in enumerate(fit.options(sig,beat,d,len(ps),bound=b,limit=32)):
        t=[round(x*960) for x in stamp[:n]]+[round(d*960)]
        units=[v-u for u,v in pairwise(t)]
        if not grid(units) or max(units)>4*min(units):continue
        x=(0.,*(skip+a for a in stamp[1:]))
        on=[sec*z for z in x];full=on[:n]+[c['span']]
        if full[1]-p.kb.sec(c['a']-p.a)<.085:continue
        if any(v-u<.080 or m%12 not in s.pcs and v-u>(.198 if b and l==n-1 else .269)
               for l,(m,u,v)in enumerate(zip(ps,full,full[1:]))):continue
        if ps[0]%12 in s.must and sum(v-u for m,u,v in zip(ps,full,full[1:]) if m==ps[0])-p.kb.sec(c['a']-p.a)<.235*c['span']:continue
        trace=[]
        if p.kb.memory.feel=='inegal':
            shape172.shape(x,ps,meter=sig,bpm=60/sec,beat=s.beat,timing='inegal',
                          min_ms=84.,transfer=True,ppq=960,trace=trace)
        yield dict(c,on=on,attack=tuple(p.a+round(z*960) for z in x),
                   shaped=dict(target,rank=j+1,pairs=trace,signature=sig))

def pair_timing(c,timing):
    # The gait player already places eligible eighth/sixteenth pairs. Use one
    # measured split (never compound offsets) on explicitly unequal stepwise groups.
    if not timing or 'shaped'not in c:return timing
    on=list(timing['on']);off=list(timing['off']);pairs=list(timing['pairs'])
    changed=0;applied=[]
    for record in c['shaped']['pairs']:
        j=record['i'];a,_,z=c['on'][j:j+3]
        if abs(a-on[j])+abs(z-on[j+2])>1.e-6:continue
        t=a+(z-a)*record['fraction']
        if min(t-a,z-t)<.081:continue
        if min(off[j]+t-on[j+1]-a,off[j+1]-t)<.038:continue
        off[j]+=t-on[j+1];on[j+1]=t
        pairs=[r for r in pairs if r['i']!=j]
        pairs.append(dict(i=j,start=a,end=z,head='run',eligible=True,unequal=True,fraction=record['fraction']))
        changed+=1;applied.append(record)
    c['shaped']['pairs']=applied
    if not changed:return timing if c['shaped']['carrier']!='pair' else None
    return dict(timing,on=on,off=off,pairs=sorted(pairs,key=lambda r:r['i']),
        moved=sum(abs(q['fraction']-.5)>1e-6 for q in pairs),eligible=sum(q['eligible']for q in pairs),
        unequal=sum(q['unequal']for q in pairs))

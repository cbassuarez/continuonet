"""Carry committed hands and exact voice destinations across independent solves.

The entire accepted segment is checked before playback. Only already verified
segments can become history. Clock units are ticks, with 960 ticks per quarter.
"""
from bisect import bisect_right
from contextlib import contextmanager,ExitStack
from functools import wraps
from types import SimpleNamespace
from unittest.mock import patch
import json,math

import grips04,keyaudit,keybed,play,voice11,voice15,voices
from r028 import ground28
from r022.movement import movement22
from r022.travel import adjust
from r024.ledger24 import canonical,evidence,fingerprint
from .contact import contact29

MS=960000


def require(ok,text):
    if not ok:
        raise ValueError(text)


def score(s):
    return dict(b=int(s['b']),d=float(s['d']),accent=abs(s['beat'])<1e-6,
                pcs=list(map(int,s['pcs'])),role=s['role'],degrees={str(k):int(v) for k,v in s['degrees'].items()},
                grip=list(map(int,s['voicing'])))


def previous(last):
    return SimpleNamespace(**dict(last,degrees={int(k):v for k,v in last['degrees'].items()}))


def exact(prior,slot,grip):
    left=prior['last']
    old=previous(left)
    u=tuple(left['grip'])
    if voices.parallel(old,slot,u,tuple(grip)):
        return False
    if any(grip[j]!=m for j,m in prior['owed']):
        return False
    return all(any(x%12==pc and y%12==dest and x-y in (1,2)
                   for x,y in zip(u,grip)) for pc,dest in voices.targets(old,slot))


def required(p,j,rows,cut):
    # A discarded lookahead cannot discharge a promise. A directed resolution
    # has a concrete rank and target, as does an explicitly bound diminution.
    if j>=len(p['structure']):
        return []
    slots=p['structure']
    owed=set()
    for a,b,pc,q,r in p['counterpoint']['required_motion']:
        if b==j:
            owed.add((r,slots[j-1]['voicing'][r],slots[j]['voicing'][r]))
    for c in p['cadential'].get('cadences',[]):
        if c['arrival']==j:
            for role,r,m,n in c['motions']:
                owed.add((r,m,n))
    out=set()
    for r,m,n in owed:
        require(any(k['pitch']==m and k['track']==2 and k['end']==cut for k in rows),
                'Unplayed approach at the cut')
        out.add((int(r),int(n)))
    if len(p['voicelines'])==len(slots):
        log=p['voicelines'][j-1]
        if log.get('action')=='bind' and log.get('keys') and 'rank' in log:
            out.add((int(log['rank']),int(log['keys'][-1])))
    return [list(x) for x in sorted(out)]


def rendered(p,raw,projection):
    original=p['fingering']['assignments']
    if projection is None:
        return original
    # Support rest, bare-bass or octave projections by checking the actual
    # schedule. The post-projection performance must have its own witness.
    tempo=raw[1]
    time=keyaudit.clock(tempo)
    points=[time(a) for a,u in tempo]
    def tick(sec):
        t=sec*MS*1000
        j=bisect_right(points,t)-1
        a,u=tempo[j]
        k=a+round((t-points[j])/u)
        require(abs(time(k)-t)<MS*.001,'Projected attack off the tick grid')
        return k
    keys={}
    for n in original:
        keys.setdefault(n['pitch'],[]).append(n)
    rows=[]
    for m,start,end,rank in projection(p):
        a,b=tick(start),tick(end)
        old=next((n for n in keys.get(m,()) if n['tick']<=a and b<=n['end']),None)
        if old and a==old['tick'] and b==old['end']:
            rows.append(old)
        elif old:
            n=dict(old,tick=a,end=b)
            n.pop('transfer',None)
            rows.append(n)
        else:
            require(any(n['track']!=2 and n['tick']<=a and b<=n['end'] for n in keys.get(m-12,())),
                    'New attack outside octave doubling')
            rows.append(dict(tick=a,end=b,pitch=m,track=2,hand='R',finger=1))
    return rows


def portion(p,midi,keep,projection=None):
    raw=keyaudit.decode(midi)
    notes,tempo,ppq=raw
    require(ppq==960,'Unknown pulse')
    total=len(p['bass'])
    require(keep is None or type(keep) is int and 0<keep<total,'Expected a cut before the lookahead')
    limit=keep or total
    cut=round(960*(p['bass'][limit][1] if keep else p['length']))
    time=keyaudit.clock(tempo)
    rows=[dict(n,end=min(n['end'],cut)) for n in rendered(p,raw,projection)
          if not keep or time(cut)-time(n['tick'])>10*MS]
    if not keep:
        require(all(b<=cut for _,b,_,_ in notes),'Source exceeds ending')
    j=next((j for j,s in enumerate(p['structure']) if s['event']==limit),len(p['structure']))
    last=score(p['structure'][j-1])
    a=round(960*p['structure'][j-1]['t'])
    at=time(a)+120*MS
    last['posture']=sorted(n['pitch'] for n in rows if n['track']==2 and time(n['tick'])<=at<time(n['end']))
    last['pace']=(time(cut)-time(a))/MS/1000/last['d']
    # Edits that remove the upper part also remove its obligations.
    due=required(p,j,rows,cut) if projection is None or last['posture'] else []
    return dict(rows=rows,tempo=[(t,u) for t,u in tempo if t<cut],cut=cut),last,due


def posterior(state,first):
    old=state['last']
    keys=old['posture']
    if not keys or len(keys)>5 or len(set(keys))!=len(keys) or keys[-1]-keys[0]>16:
        return {}
    x=movement22.local(old,first,keys,old['pace'])
    prob,_=movement22.forward(movement22.load('current',True),x,None,0.)
    return {k:float(v) for k,v in prob.items()}


def layout(player,prior,protect):
    # Keep the remainder of the incoming plan. Bridge at most two grips
    # inside its native graph. Hard obligations outrank the movement prior.
    e=player.env
    layers,edges,_=e.graph
    last=prior['last']
    old=tuple(last['grip'])
    middle=movement22.midpoint(last['posture'] or old)
    first=e.sl[0]
    distribution=posterior(prior,dict(b=first.b,d=first.d,accent=abs(first.beat)<1e-6,pcs=first.pcs))
    possibilities=[]
    for a,u in enumerate(layers[0]):
        if not exact(prior,first,u):
            continue
        shift=abs(movement22.midpoint(u)-middle)
        chance=distribution.get('near' if shift<5 else 'full',1.)
        price=sum(abs(m-n) for m,n in zip(u,old))+.65*shift-math.log(max(chance,.001))
        for b,v in enumerate(layers[1] if len(layers)>1 else [()]):
            if len(layers)>1 and edges[0][a,b]<=0:
                continue
            if len(layers)>2 and edges[1][b,layers[2].index(e.path[2])]<=0:
                continue
            extra=0 if not v else sum(abs(m-n) for m,n in zip(v,e.path[1]))
            possibilities.append((price+extra,u,v))
    for _,u,v in sorted(possibilities):
        path=[u]+([v] if v else [])+e.path[2:]
        enter,leave,carry,cp=protect(e.sl,path)
        if cp['unprepared'] or cp['parallels'] or any(r[-1] is None for r in cp['required_motion']):
            continue
        enter[0].update(m for j,m in prior['owed'])
        e.path,e.enter,e.leave,e.carry,e.cp=path,enter,leave,carry,cp
        return
    raise ValueError('No compatible entrance grip')


@contextmanager
def approach(state,thin):
    native=voice11.Player.prepare
    propose=grips04.choose
    def prepare(p,i,protect):
        native(p,i,protect)
        if i==0:
            layout(p,state,protect)
    def reduce(p,i,events,quiet):
        original=propose(p,i,events,quiet)
        if i or not thin:
            return original
        return adjust(p,i,original,0,'thin')
    with patch.object(voice11.Player,'prepare',prepare),patch.object(grips04,'choose',reduce):
        yield


def state_of(prior):
    if prior is None:
        return None
    require(type(prior) is dict and set(prior)=={'digest','body'} and
            fingerprint(prior['body'])==prior['digest'],'Damaged hand history')
    state=prior['body']
    try:
        require(state['version']==29 and state['closed'] is False,'Not an open R029 return')
        physical=state['physical']
        last=state['last']
        time=keyaudit.clock(physical['tempo'])
        grip=last['grip']
        pitches=lambda v:all(type(m) is int and 0<=m<128 for m in v)
        require(type(state['stages']) is int and state['stages']>0 and
                state['instrument'] in ('harpsichord','organ') and
                state['starts'][0]==0 and state['starts']==sorted(set(state['starts'])) and
                len(state['starts'])<=state['stages'] and
                all(type(t) is int and t in dict(physical['tempo']) for t in state['starts']) and
                all(time(physical['cut'])-time(t)<1100*MS and
                    not any(n['tick']<t<n['end'] for n in physical['rows']) for t in state['starts'][1:]) and
                len(state['owed'])==len(set(r for r,_ in state['owed'])) and
                len(grip)==3 and pitches(grip) and grip==sorted(set(grip)) and
                pitches([last['b'],*last['posture']]) and type(last['accent']) is bool and
                all(type(t) in (float,int) and t>0 for t in (last['d'],last['pace'])) and
                type(last['role']) is str and last['pcs'] and
                all(type(m) is int and 0<=m<12 for m in [*last['pcs'],*previous(last).degrees.values()]) and
                all(type(r) is int and 0<=r<3 and pitches([m]) for r,m in state['owed']) and
                contact29._valid(physical),'Invalid prior hand')
    except (TypeError,AttributeError,KeyError,IndexError,AssertionError) as err:
        raise ValueError('Malformed prior hand') from err
    return state


def retain(merged,prior,p,last,due,closed):
    # Drop only at verified cuts. Past the longest finger and key interaction,
    # no release from a discarded block can constrain the next attack.
    starts=(prior['starts'] if prior else [])+[merged['start']]
    time=keyaudit.clock(merged['tempo'])
    chosen=max([0]+[a for a in starts if time(merged['cut'])-time(a)>=1100*MS])
    rows=[contact29._shift(r,-chosen) for r in merged['rows'] if r['tick']>=chosen]
    part=dict(cut=merged['cut']-chosen,tempo=[[a-chosen,u] for a,u in merged['tempo'] if a>=chosen],rows=rows)
    require(contact29._valid(part),'Unverified hand after pruning')
    body=dict(version=29,physical=part,last=last,owed=due,starts=[v-chosen for v in starts if v>=chosen],
              instrument=p['instrument'],closed=closed,stages=(prior['stages'] if prior else 0)+1)
    # ECMAScript serializes integral numeric fields without a decimal point.
    def portable(x):
        n=float(x)
        return int(n) if n.is_integer() else n
    clean=json.loads(canonical(body),parse_float=portable)
    return dict(digest=fingerprint(clean),body=clean)


def sevenths(p,keep):
    # Include marked arrivals and written returns even if the planner never
    # recognized its own omission. A finish after the cut is not an arrival.
    written=ground28.written(p,{})
    for row in p['round024']['details'].get('approaches',()):
        if row['family']=='retained-seventh':
            written[row['slot']]=row
    return {i:r for i,r in written.items() if keep is None or r['event']<keep}


def complete(p,required,rows):
    for i,r in required.items():
        a,b=p['structure'][i:i+2]
        start,join,end=(round(960*t) for t in (a['t'],b['t'],b['t']+b['d']))
        root=r['local_pc']
        steps={0:0,5:-1 if r['degree']=='V' else -2,10:-3}
        def coverage(m,t,u):
            return sum(max(0,min(n['end'],u)-max(t,n['tick'])) for n in rows
                       if n['track']==2 and n['pitch']==m)
        require(not r.get('faults') and any(n['track']!=2 and n['pitch']==b['b'] and
                n['tick']==join for n in rows),'Incomplete retained seventh')
        for x,y in zip(a['voicing'],b['voicing']):
            require(steps.get((x-root)%12)==y-x,'Wrong register or third at the seventh')
            if x==y:
                require(any(n['track']==2 and n['pitch']==x and n['tick']<join<n['end']
                            for n in rows),'Seventh reattacked')
            else:
                require(5*coverage(x,start,join)>=join-start and
                        5*coverage(y,join,end)>=end-join,'Missing line into arrival')


@contextmanager
def reserve(required):
    native=voice15.Player.prepare
    def prepare(r,i,protect):
        native(r,i,protect)
        if i in required:
            r.log[-1]['reserved29']=ground28.reserve(r.env,i,required[i],protect)
    with patch.object(voice15.Player,'prepare',prepare):
        yield


def postponement(p,ms,owed):
    mpb=int(p['trajectory'][0]['mpb'])
    ticks=math.ceil((ms+1)*MS/mpb)
    protected={m for _,m in owed}
    plan={}
    for n in p['actions']:
        if n['i'] or n['hand']!='R' or n['kind'] not in ('place','spread') or n['m'] in protected:
            continue
        a=round(960*n['on'])+ticks
        if a*mpb<=119*MS and (round(960*n['end'])-a)*mpb>=120*MS:
            plan[n['m']]=a
    return plan


@contextmanager
def reset(base,plan):
    """Offer delayed support inside the native realizer, before fingering."""
    native=keybed.Bed.commit
    perform=play.perform
    def commit(bed,events,i,end):
        if i:
            return native(bed,events,i,end)
        e=bed.right.env
        free=plan.keys()-set(e.enter[i])-set(e.carry[i])-set(e.leave[i])
        seq=[(plan[m] if h=='R' and m in free and k in ('place','spread') else a,u,m,h,k,v)
             for a,u,m,h,k,v in events]
        return native(bed,seq,i,end)
    def clock(*args,**kw):
        return perform(*args,**dict(kw,clock33=[e['mpb'] for e in base['trajectory']]))
    with patch.object(keybed.Bed,'commit',commit),patch.object(play,'perform',clock):
        yield


def only_support(p,other,plan):
    for k in ('instrument','structure','bass','registration','seed'):
        require(p.get(k)==other.get(k),'Changed musical plan')
    clock=lambda x:[n['mpb'] for n in x['trajectory']]
    require(clock(p)==clock(other),'Changed pulse')
    def actions(x):
        return sorted(x,key=canonical)
    moved=[dict(n,on=plan[n['m']]/960) if not n['i'] and n['hand']=='R' and n['m'] in plan
           and n['kind'] in ('place','spread') else n for n in p['actions']]
    require(actions(moved)==actions(other['actions']),'Other actions changed')


def judge(p,request,state,projection):
    import reader
    keep=request.get('keep')
    inc,last,due=portion(p,reader.verified29(p),keep,projection)
    if projection is None:
        complete(p,sevenths(p,keep),inc['rows'])
    if state:
        require(state['instrument']==p['instrument'],'Instrument changed at return')
        first=score(p['structure'][0])
        require(exact(state,previous(first),first['grip']),'Incompatible entrance guide')
        require(all(any(n['pitch']==m and n['track']==2 and n['tick']==0 for n in inc['rows'])
                    for j,m in state['owed']),'Missed promised resolution')
    merged=contact29.solve(state['physical'] if state else None,inc,max_ms=80)
    require(merged is not None,'No continuous hand within 80 ms')
    result=retain(merged,state,p,last,due,keep is None)
    return dict(after=result,pause_ms=merged['pause_ms'],edits=merged['edits'],notes=len(inc['rows']),
                before=request['after']['digest'] if state else None,keep=keep,
                resolved=state['owed'] if state else [],source=p['round024']['sha256'])


def linked(lock,decline):
    def decorate(read):
        @wraps(read)
        def call(*args,continuation=None,projection=None,**kw):
            if continuation is None:
                require(projection is None,'A projection requires an emitted schedule')
                return read(*args,**kw)
            require(isinstance(continuation,dict) and not set(continuation)-{'after','keep'},'Invalid continuation')
            state=state_of(continuation.get('after'))
            with lock:
                first=read(*args,**kw)
                base=first['round024']['sha256']
                required=sevenths(first,continuation.get('keep')) if projection is None else {}
                refusals=[]
                arrival=set()
                def attempt(mode,delay=None):
                    opts=kw
                    if mode in ('withdraw','clarify'):
                        hand=dict(kw.get('rh_options') or {})
                        targets=arrival if mode=='clarify' else set(required)
                        hand['omit']=sorted(set(hand.get('omit',()))|targets)
                        opts=dict(kw,rh_options=hand)
                    with ExitStack() as scope:
                        if state and mode!='ordinary':
                            scope.enter_context(approach(state,mode=='thin'))
                        if mode in ('reserve','withdraw','clarify'):
                            scope.enter_context(reserve(required))
                        if delay:
                            scope.enter_context(reset(*delay))
                        value=first if mode=='ordinary' and not delay else read(*args,**opts)
                    if mode=='reserve' and not delay:
                        arrival.update(i+1 for i,r in sevenths(value,continuation.get('keep')).items()
                                       if r.get('faults')==['arrival third'])
                    result=judge(value,continuation,state,projection)
                    return value,result
                modes=['ordinary']
                if state:
                    modes.append('near')
                if required:
                    modes.extend(('reserve','clarify','withdraw'))
                if state:
                    modes.append('thin')
                for mode in modes:
                    if mode=='clarify' and not arrival:
                        continue
                    try:
                        p,outcome=attempt(mode)
                    except (ValueError,AssertionError) as err:
                        refusals.append(dict(mode=mode,reason=str(err)[:180]))
                        continue
                    if outcome['pause_ms'] and projection is None:
                        plan=postponement(p,outcome['pause_ms'],state['owed'])
                        if plan:
                            try:
                                other,trial=attempt(mode,(p,plan))
                                require(trial['pause_ms']==0,'Still needs a pause')
                                only_support(p,other,plan)
                                p,outcome=other,dict(trial,support=sorted(plan.items()),
                                                    replaced_ms=outcome['pause_ms'])
                            except (ValueError,AssertionError) as err:
                                refusals.append(dict(mode='support',reason=str(err)[:180]))
                    trace=p['round024']
                    trace['join29']=dict(outcome,mode=mode,original=base,refusals=refusals)
                    trace['evidence']=evidence(p)
                    return p
            raise decline('No verified reading',[dict(stage='continued hand',attempts=refusals)])
        return call
    return decorate

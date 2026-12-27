"""One optional entry on an ordinary written return, using completed contacts.

At the existing draw, retain the three noisy logits on eligible entries only.
Use the verified contact ledger to score the prefix that actually survived the
search. Re-enter the same solver only when this would change a sampled choice.
"""
from contextvars import ContextVar
from functools import wraps
import keyaudit,math
from r025.returns import returns25
from r024.ledger24 import evidence,canonical
from r025.returns import echo25
from r027 import memory27 as net
from r029.join29 import require,sevenths
from r030 import measured30 as measured

_active=ContextVar('ordinary42',default=None)


def validate(row):
    if row is None:
        return
    meter,j,pitch,name,fig,sig,d,beat,role,pcs,must=row['written']
    number=lambda x:type(x) in (float,int) and math.isfinite(x)
    pcs_ok=lambda v:type(v) is list and all(type(n) is int and 0<=n<12 for n in v)
    require(type(j) is int and j>=0 and type(pitch) is int and 0<=pitch<128 and
            all(type(s) is str for s in (meter,name,fig,role)) and type(sig) is int and
            number(d) and d>0 and number(beat) and pcs_ok(pcs) and pcs_ok(must),
            'Malformed written return')
    try:
        expected=returns25.written(d,beat,meter)[1:]
    except (ValueError,OverflowError,ZeroDivisionError):
        raise ValueError('Invalid written meter') from None
    require(tuple(row['x'][1:4])==expected,'Observation disagrees with the written rhythm')


def anchor(k):
    ctx=_active.get()
    chosen=ctx and ctx[2]
    if chosen and k in chosen['fixed']:
        return chosen['fixed'][k]


def bass_end(k,m,stop):
    ctx=_active.get()
    chosen=ctx and ctx[2]
    if chosen:
        return chosen['lower'].get((k,m),stop)
    return stop


def plan(base,site):
    # The donor's lift controls the bass. Hold the earlier release plan and
    # the original donor and touch on protected chords and their lead-in.
    hold=protected(base)
    fixed={k:(t['action'],t['mode']) for k,t in enumerate(base['trajectory'])
           if k>site['event'] and (k in hold or k+1 in hold)}
    lower={(a['event'],a['m']):round(a['end']*960) for a in base['actions']
           if a['hand']=='L' and a['kind'] in ('bass','octave') and a['event']>=site['event']}
    return dict(site,lower=lower,fixed=fixed)


def gate(player,i,logits,noise):
    ctx=_active.get()
    if ctx is None or not i or not player.pool20:
        return logits
    past,keep,selected=ctx
    env=player.env
    s=env.sl[i]
    j=s.event
    if (j==0 or past+j<8 or (keep is not None and j>=keep)
            or j>=env.n*env.cycles or len(env.parts[j])!=1 or s.d not in echo25._LENGTHS
            or not echo25._free(player,i)):
        return logits
    if selected and selected['event']!=j:
        return logits
    row=player.log[-1]
    row['draw42']=(logits+noise).tolist()
    if selected:
        d=selected['delta']/2
        return logits+[0.,-d,d]
    return logits


def observations(p,decoded):
    """Use only the retained schedule of a stream, never the preview MIDI."""
    if 'join29' in p['round024']:
        return measured.remember(p)
    notes,tempo,ppq=decoded
    require(ppq==960,'Unknown grid')
    clock=keyaudit.clock(tempo)
    bass=[(round(t*ppq),m,clock(round(t*ppq))) for m,t,*_ in p['bass']]
    played=set((a,m) for a,b,m,h in notes if h==0)
    edge=round(p['length']*ppq)
    bass.append((edge,0,clock(edge)))
    hits=[(a,m,clock(a)) for a,b,m,h in notes if h==2]
    meter=echo25._meter(p,p['meter'])
    xs=net.observe(p['structure'],meter,bass,hits,len(bass)-1)
    guides={s['event']:s for s in p['structure']}
    return [dict(written=measured.signature(guides[i],meter),x=x)
            if x and bass[i][:2] in played else None for i,x in enumerate(xs)]


def correction(xs,lag):
    return net.score(xs,lag,'full')


def protected(p):
    slots=p['structure']
    # The finish reuses the final cycle number, even for one-pass jobs.
    starts=[s['event'] for s in slots if not s['part'] and not s['local']]
    cycles=len(p['plans'])
    end=starts[cycles] if len(starts)>cycles else len(p['bass'])
    blocked=set(range(end,len(p['bass'])))
    for c in p['cadential']['cadences']:
        blocked.update(slots[c[k]]['event'] for k in ('approach','arrival'))
    for a in p['round024']['details'].get('approaches',()):
        blocked.update([a['event'],a['event']+1])
    for i in sevenths(p,None):
        j=slots[i]['event']
        blocked.update((j,j+1))
    return blocked


def opportunities(p,prior,seen):
    blocked=protected(p)
    trace=p['round024']
    for v in p['voicelines']:
        if 'draw42' not in v:
            continue
        i=v['slot']
        j=p['structure'][i]['event']
        if (j>=len(seen) or not seen[j] or i in trace['omit'] or v.get('prior')
                or blocked.intersection((j-1,j,j+1))):
            continue
        history=(prior+seen[:j])[-16:]
        reset=max((k for k,r in enumerate(history) if r is None),default=-1)
        history=history[reset+1:]
        lag=next((n for n in (16,8) if len(history)>=n
                  and history[-n]['written']==seen[j]['written']),None)
        if lag is None:
            continue
        xs=[r['x'] for r in history]
        delta=correction(xs,lag)
        draw=v['draw42']
        def choose(d):
            z=[draw[0],draw[1]-d/2,draw[2]+d/2]
            return max(range(3),key=z.__getitem__)
        baseline=choose(0.)
        if v.get('entry14')!=('free','plain','ornament')[baseline]:
            continue
        yield dict(event=j,slot=i,lag=lag,depth=len(xs),delta=delta,
                   baseline=baseline,choice=choose(delta),cue=int(xs[-lag][0]+.5))


def witness(p,raw,j):
    notes,tempo,ppq=raw
    trace=p['round024']
    starts=[round(q*ppq) for m,q,*_ in p['bass']]+[round(p['length']*ppq)]
    cut=starts[j]
    hold=protected(p)
    frozen=[(starts[k],starts[k+1]) for k in sorted(hold) if k<len(p['bass'])]
    def kept(r):
        return (r['tick']<cut or r['track']!=2
                or any(r['tick']<b and r['end']>a for a,b in frozen))
    def fingers(rows):
        return sorted(canonical(r) for r in rows if kept(r))
    fixed=dict(clock=(tempo,ppq),keys=[n for n in notes if n[0]<cut or n[3]!=2 or
                   any(n[0]<b and n[1]>a for a,b in frozen)],
               fingers=fingers(p['fingering']['assignments']),protected=hold,
               score=[p.get(k) for k in ('bass','key','meter','time_signature','instrument',
                                      'seed','registration','structure','cadential')],
               omissions=trace['omit'])
    if 'join29' in trace:
        join=trace['join29']
        body=join['after']['body']
        w=body['physical']
        origin=body['starts'][-1]
        fixed.update(pause=join['pause_ms'],tempo=w['tempo'],extent=w['cut'],starts=body['starts'],
                     before=join['before'],owed=body['owed'],resolved=join['resolved'],last=body['last'],
                     committed=sorted(canonical(r) for r in w['rows'] if r['tick']<origin or
                                      kept(dict(r,tick=r['tick']-origin,end=r['end']-origin))))
        pitches=[m for a,m in sorted((r['tick'],r['pitch']) for r in w['rows']
                    if r['track']==2 and cut<=r['tick']-origin<starts[j+1])]
    else:
        pitches=[m for a,b,m,h in notes if h==2 and cut<=a<starts[j+1]]
    return fixed,pitches


def compare(base,raw,trial,seen,site):
    import reader
    j,i=site['event'],site['slot']
    v=trial['voicelines'][i]
    require(v.get('draw42')==base['voicelines'][i]['draw42'] and
            v.get('entry14')==('free','plain','ornament')[site['choice']],'withdrawn draw')
    other=keyaudit.decode(reader.verified42(trial))
    actual=observations(trial,other)
    require(actual[j] is not None,'missing delivered target')
    require(actual[:j]==seen[:j],'changed history')
    a,before=witness(base,raw,j)
    b,after=witness(trial,other,j)
    for k in a:
        require(a[k]==b[k],'changed '+k)
    require(before!=after,'same upper pitches')
    return dict(before=before,after=after,activity=[int(r[j]['x'][0]+.5) for r in (seen,actual)])


def select(read,args,kw,prior,keep):
    import reader
    token=_active.set((len(prior),keep,None))
    try:
        base=read(*args,**kw)
    finally:
        _active.reset(token)
    if not any('draw42' in v for v in base['voicelines']):
        return base
    raw=keyaudit.decode(reader.verified42(base))
    seen=observations(base,raw)
    offers=list(opportunities(base,prior,seen))
    log=dict(status='unchanged',reference=base['round024']['sha256'],offers=offers,attempts=[])
    winner=base
    for site in offers:
        if site['choice']==site['baseline']:
            continue
        if len(log['attempts'])>=2:
            break
        attempt=dict(event=site['event'])
        log['attempts'].append(attempt)
        token=_active.set((len(prior),keep,plan(base,site)))
        try:
            with echo25.matched(base):
                trial=read(*args,**kw)
            heard=compare(base,raw,trial,seen,site)
        except (ValueError,AssertionError) as err:
            attempt['reason']=str(err)[:140]
            log['status']='declined'
        else:
            winner=trial
            log.update(status='accepted',event=site['event'],lag=site['lag'],**heard)
            break
        finally:
            _active.reset(token)
    trace=winner['round024']
    trace['memory42']=log
    trace['evidence']=evidence(winner)
    return winner


def ordinary(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,**kw):
            cont=kw.get('continuation')
            if (kw.get('projection') is not None or kw.get('clauses') or kw.get('breath')
                    or not kw.get('anticipate',True) or any(kw.get(k) is not None for k in
                        ('study','stroke','remember','pince','repeat','opening','upper','answer'))
                    or (cont is not None and (type(cont) is not dict or 'recall' in cont))):
                token=_active.set(None)
                try:
                    return read(*args,**kw)
                finally:
                    _active.reset(token)
            with lock:
                prior=measured.checked(measured.state_of((cont or {}).get('after')))
                keep=(cont or {}).get('keep')
                require(keep is None or type(keep) is int and keep>0,'Expected a positive cut')
                for row in prior:
                    validate(row)
                return select(read,args,kw,prior,keep)
        return call
    return decorate

"""Resolve a fully written retained seventh at the edge of a repeated statement."""
from contextlib import contextmanager
from unittest.mock import patch

import keyaudit
import keybed
import legacy06
import play
import substitution15
import voice15
from r022.cadence import policy
from r022.runtime import handle
from r024.fixed24 import constrain
from r024.physical.physical24 import analyze
from r025.anticipate.anticipate25 import commitments


def written(p, marks):
    """Count a written finish separately, even when it shares the last cycle id."""
    slots=p['structure']
    if not p['key'].endswith('m'):
        return {}
    found={}
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        if (b['local']<=0 or (i+2<len(slots) and slots[i+2]['local']!=0)
            or a['part'] or b['part'] or a['event']+1!=b['event']
            or set(a['degrees'])!={7,6,3} or set(b['degrees'])!={8,5,3}
            or len(a['must'])!=3 or len(b['must'])!=3):
            continue
        row=policy.target(p['key'],a,b,True,marks.get(b['event']))
        if (not row or row['family']!='retained-seventh' or
            b['degrees'][5]!=(b['b']+7)%12 or b['degrees'][8]!=b['b']%12):
            continue
        kind=('terminal' if i+2==len(slots) else
              'return' if slots[i+2]['cycle']!=b['cycle'] else 'before-finish')
        found[i]=dict(row,clause=kind,slot=i)
    if not any(r['clause']!='terminal' for r in found.values()):
        return {}
    return found


def reserve(e,i,row,protect):
    """A ranked destination must remain reachable on both sides of the join."""
    root=row['local_pc']
    steps={0:0,5:-1 if row['degree']=='V' else -2,10:-3}
    x=e.path[i]
    y=tuple(m+steps[(m-root)%12] for m in x)
    held=next(m for m in x if m%12==root)
    if y!=e.path[i+1]:
        layers,edges,_=e.graph
        if y not in layers[i+1] or edges[i][layers[i].index(x),layers[i+1].index(y)]<=0:
            raise ValueError('No admissible arrival')
        k=i+2
        def continuations():
            if k==len(e.path):
                yield []
                return
            old=e.path[k]
            cost=lambda v:sum(abs(m-n) for m,n in zip(v,old))
            for v in sorted(layers[k],key=cost):
                j=layers[k].index(v)
                if (edges[k-1][layers[k-1].index(y),j]>0 and (k+1==len(e.path) or
                    edges[k][j,layers[k+1].index(e.path[k+1])]>0)):
                    yield [v]
        for connection in continuations():
            path=e.path[:i+1]+[y]+connection+e.path[k+1:]
            enter,leave,carry,cp=protect(e.sl,path)
            if (cp['unprepared'] or cp['parallels'] or any(r[-1] is None for r in cp['required_motion'])
                or carry[i]!=e.carry[i] or not enter[i]<=e.enter[i]
                or i and leave[i-1]!=e.leave[i-1]):
                continue
            enter[i].update(e.enter[i])
            e.path,e.cp=path,cp
            for j in range(i,min(i+4,len(path))):
                e.enter[j],e.leave[j],e.carry[j]=enter[j],leave[j],carry[j]
            break
        else:
            raise ValueError('Unprepared connecting grip')
    e.leave[i].add(held)
    e.carry[i+1].add(held)
    return held


@contextmanager
def schedule(base,required):
    # The reader owns the job lock. Leave timing in the native feedback path.
    native=voice15.Player.prepare
    perform=play.perform
    clock=[int(s['mpb']) for s in base['trajectory']]
    commit=keybed.Bed.commit
    finger=voice15.Player.finger
    start=round(960*base['structure'][min(required)]['t'])
    saved=commitments(base,start)

    octaves={(r['i'],r['m']):round(r['on']*960)
             for r in base['actions'] if r['kind']=='cadence-octave'}

    def previous(bed,events,i,end):
        # Preserve the original left-hand gates while the keybed can still
        # decline collisions or request another grip.
        def prior(a,u,m,h,k):
            if h=='L':
                if k=='cadence-octave':
                    a=octaves.get((i,m),a)
                contact=saved.get((a,0 if k=='bass' else 1,m))
                if contact is not None:
                    return a,contact['end']
            return a,u
        events=[(*prior(a,u,m,h,k),m,h,k,v) for a,u,m,h,k,v in events]
        return commit(bed,events,i,end)

    def lifts(r,i):
        if i>min(required):
            return finger(r,i)
        orders={}
        for n in r.kb.notes:
            a,m=n['a'],n['m']
            old=saved.get((a,2,m))
            if old and r.a<old['end']<n['u']<=r.b:
                orders[i,a,m]=old['end']
        with patch.object(r,'order15',r.order15|orders):
            return finger(r,i)

    def matched(*args,**kw):
        return perform(*args,**dict(kw,clock33=clock))

    def prepare(r,i,protect):
        native(r,i,protect)
        if i in required:
            held=reserve(r.env,i,required[i],protect)
            r.log[-1]['reserved28']=held

    with patch.object(play,'perform',matched),patch.object(voice15.Player,'prepare',prepare):
        with patch.object(keybed.Bed,'commit',previous),patch.object(voice15.Player,'finger',lifts):
            yield


def prove(base,trial,start,omit):
    trace=trial['round022']
    for k in ('bass','seed','key','registration','expanded','meter','instrument'):
        if base[k]!=trial[k]:
            raise ValueError('Changed '+k)
    if any(r['faults'] for r in trace['details']['approaches']):
        raise ValueError('Incomplete arrival')
    for row in trace['details']['approaches']:
        if row['family']!='retained-seventh':
            continue
        keys=[line['start'] for line in row['lines'] if line['fixed']]
        join=row['join']
        if len(keys)!=1 or not any(n['track']==2 and n['pitch']==keys[0] and n['tick']<join<n['end']
                                   for n in trial['fingering']['assignments']):
            raise ValueError('Common tone in another octave')
    if any(n['i'] in omit and n['hand']=='R' and n['kind'] not in
           ('place','resolution','spread') for n in trial['actions']):
        raise ValueError('Ornament in a withdrawn position')
    def prior(p):
        return [n for n in p['actions'] if n['hand']!='R' or round(n['on']*960)<start]
    if prior(base)!=prior(trial):
        raise ValueError('Earlier action or left hand')
    def earlier(p):
        return [r for r in p['structure'] if round(r['t']*960)<start]
    if earlier(base)!=earlier(trial):
        raise ValueError('Earlier voice')
    raw=keyaudit.decode(legacy06.encode(trial))
    if raw[1:]!=keyaudit.decode(legacy06.encode(base))[1:]:
        raise ValueError('Changed timing')
    witness=constrain(base,trial,raw,start)
    if not witness or not substitution15.verify(*raw,witness['assignments']):
        raise ValueError('Earlier finger')
    trial['fingering']=witness
    if commitments(base,start)!=commitments(trial,start):
        raise ValueError('Changed a committed finger')
    if (trial['counterpoint']['unprepared'] or trial['counterpoint']['parallels'] or
        analyze(trial,raw)['summary']['unresolved_exact']):
        raise ValueError('Unresolved motion')


def plan(base,packet,respond):
    original=base['round022']
    cfg=packet['config']
    req=cfg['round022']
    if req['mode']!='cadence':
        return base
    marks=policy.requests(req.get('landings'))
    boundaries=written(base,marks)
    if not boundaries:
        return base
    marks.update({r['event']:r['degree'] for r in boundaries.values()})
    before=policy.inspect(base,marks)
    def label(rows):
        for row in rows:
            if row['slot'] in boundaries:
                row['clause']=boundaries[row['slot']]['clause']
    label(before)
    original['details']['approaches']=before
    problems=[r for r in before if r['slot'] in boundaries and r['faults']]
    audit=original['ground28']=dict(source=original['sha256'],selected=False,
        faults=[dict(slot=r['slot'],issues=r['faults']) for r in problems],refusals=[])
    if not problems:
        return base
    first=problems[0]
    start=first['start']
    required={i:r for i,r in boundaries.items() if i>=first['slot']}
    options=cfg['rh_options']
    omit=set(options['omit'])
    attempts=[set()]
    # Preserve the later statements' ornament draws when only one place fails.
    # At most three probes in total, independent of the number of returns.
    for extra in attempts:
        muted=sorted(omit|extra)
        job=dict(packet,config=dict(cfg,rh_options=dict(options,omit=muted),
                                   round022=dict(req,landings=marks)))
        try:
            with schedule(base,required):
                trial=handle(job,respond)
            prove(base,trial,start,muted)
        except (ValueError,AssertionError,legacy06.Rejected) as exc:
            retry={first['slot']}
            if exc.args[:1]==('No verified reading',):
                record=exc.args[1][-1]
                why=record.get('reason',record['stage'])
                if record.get('weak'):
                    retry={r['slot'] for r in record['weak']} & required.keys()
            else:
                why=str(exc)
            audit['refusals'].append(dict(reason=why[:140] or 'Native guard',suppressed=sorted(extra)))
            if len(attempts)==1:
                for choice in (retry-omit,set(required)-omit):
                    if choice not in attempts:
                        attempts.append(choice)
            continue
        trace=trial['round022']
        label(trace['details']['approaches'])
        trace['changed']=True
        if 'coverage24' in original:
            trace['coverage24']=original['coverage24']
        trace['ground28']=dict(audit,selected=True,start=start,held=sorted(required),
                               suppressed=sorted(extra),pinned=len(commitments(base,start)))
        return trial
    return base


def recover(packet,respond,exc):
    """At a rejected seed there is no performance to preserve. Offer the same
    figures with optional activity withdrawn only on the written approaches.
    Require every position, including the pre-ending, before returning it.
    """
    from fractions import Fraction
    import decisions
    cfg=packet['config']
    req=cfg['round022']
    if (exc.args[:1]!=('No verified reading',) or len(exc.args)<2 or not exc.args[1]
        or exc.args[1][0].get('stage')!='coverage' or req['mode']!='cadence'):
        return
    meter=cfg.get('meter',3)
    quarters=float(Fraction(meter)*4) if '/' in str(meter) else meter
    key=cfg.get('key','C')
    slots=decisions.written(cfg['text'],key,quarters,cfg.get('bass'),cfg.get('passes',1),cfg.get('finish'))[1]
    marks=policy.requests(req.get('landings'))
    required=written(dict(structure=[vars(s) for s in slots],key=key),marks)
    if not required:
        return
    options=cfg['rh_options']
    extra=sorted(required.keys()-set(options['omit']))
    if not extra:
        return
    marks.update({r['event']:r['degree'] for r in required.values()})
    job=dict(packet,config=dict(cfg,rh_options=dict(options,omit=sorted(options['omit']+extra)),
                               round022=dict(req,landings=marks)))
    native=voice15.Player.prepare
    def prepare(r,i,protect):
        native(r,i,protect)
        if i in required:
            r.log[-1]['reserved28']=reserve(r.env,i,required[i],protect)
    try:
        with patch.object(voice15.Player,'prepare',prepare):
            p=handle(job,respond)
        trace=p['round022']
        if any(r['faults'] for r in trace['details']['approaches']):
            return
        raw=keyaudit.decode(legacy06.encode(p))
        if p['counterpoint']['parallels'] or analyze(p,raw)['summary']['unresolved_exact']:
            return
    except (AssertionError,ValueError,legacy06.Rejected):
        return
    trace['recovered28']=dict(previous=exc.args[1][0]['sha256'],suppressed=extra)
    return p,job

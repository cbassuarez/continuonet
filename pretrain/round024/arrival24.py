"""Preserve an exact retained seventh through the adaptive ending decision."""
from contextlib import contextmanager, nullcontext
from unittest.mock import patch
import keyaudit
import keybed
import legacy06
import substitution15
import voice11
import voice15
import play
from r022.runtime import handle
from .fixed24 import constrain


@contextmanager
def reach(base,target):
    """Give the occupied hand a last proposal on the original attack schedule."""
    rank,start,end=target['slot'],target['start'],target['join']
    first={}
    for n in base['fingering']['assignments']:
        if n['hand']=='R' and start<=n['tick']<start+(end-start)//2:
            m=n['pitch']
            first[m]=min(first.get(m,end),n['tick'])
    commit=keybed.Bed.commit
    finger=voice15.Player.finger

    def attacks(bed,events,i,stop):
        r=getattr(bed,'right',None)
        if i!=rank or not r or stop!=end:
            return commit(bed,events,i,stop)
        # A new leave obligation need not make a free entry a downbeat.
        # Preserve incoming resolutions, ties and all ornamental attacks.
        free=set(r.env.path[i])-r.env.enter[i]-r.env.carry[i]
        def onset(a,u,m,h,k):
            if h=='R' and m in free and k in ('place','spread','resolution') and u==end:
                return max(a,first.get(m,a))
            return a
        return commit(bed,[(onset(a,u,m,h,k),u,m,h,k,v) for a,u,m,h,k,v in events],i,stop)

    def releases(r,i):
        if i==rank-1:
            # Reuse actual orders that a fresh whole-score search can forget.
            orders={(i,a,m):u for m,a,_,u in base['voicelines'][i].get('earlier15',())}
        elif i==rank and r.kb.sec(r.b-r.a)>.35:
            fixed=r.env.enter[i]|r.env.carry[i]|r.env.leave[i]
            # Only release a free support during this figure. The common
            # seventh is already in leave. Keep all of the native lift checks.
            orders={(i,n['a'],n['m']):r.b-r.kb.ticks(.105) for n in r.held
                    if n['hand']=='R' and n['a']<r.a and n['u']==r.b and n['m'] not in fixed}
        else:
            return finger(r,i)
        with patch.object(r,'order15',r.order15|orders):
            return finger(r,i)

    with patch.object(keybed.Bed,'commit',attacks),patch.object(voice15.Player,'finger',releases):
        yield


@contextmanager
def retained(base,target):
    # Apply after the inherited re-grip and before the learned ornament features.
    # There is exactly one permitted answer for the three ordered voices.
    rank=target['slot']
    root=target['local_pc']
    steps={0:0,5:-1 if target['degree']=='V' else -2,10:-3}
    prepare=voice15.Player.prepare
    ending=voice11.Player.ending

    perform=play.perform
    def same_clock(*args,**kw):
        if base is None:
            return perform(*args,**kw)
        return perform(*args,**dict(kw,clock33=[int(s['mpb']) for s in base['trajectory']]))

    def place(self,i,protect):
        prepare(self,i,protect)
        if i!=rank:
            return
        e=self.env
        x=e.path[i]
        if {(m-root)%12 for m in x}!=set(steps):
            raise ValueError('No exposed seventh')
        y=tuple(m+steps[(m-root)%12] for m in x)
        held=next(k for k in x if k%12==root)
        if y==e.path[i+1]:
            e.leave[i].add(held)
            e.carry[i+1].add(held)
            return
        layers,edges,_=e.graph
        if y not in layers[i+1] or edges[i][layers[i].index(x),layers[i+1].index(y)]<=0:
            raise ValueError('No admissible arrival')
        next_path=e.path[:i+1]+[y]
        enter,leave,carry,proof=protect(e.sl,next_path)
        if (proof['unprepared'] or proof['parallels'] or
            any(a[-1] is None for a in proof['required_motion']) or
            any(leave[j]!=e.leave[j] for j in range(i)) or carry[i]!=e.carry[i]):
            raise ValueError('A preceding obligation would change')
        # A locally bound note may have added an entrance at the approach.
        enter[i].update(e.enter[i])
        leave[i].add(held)
        carry[i+1].add(held)
        e.path,e.enter,e.leave,e.carry,e.cp=next_path,enter,leave,carry,proof

    def preserve(self,i,protect,response):
        if i!=rank+1:
            return ending(self,i,protect,response)
        self.log[-1]['retained24']=True

    with patch.object(play,'perform',same_clock),patch.object(voice15.Player,'prepare',place),patch.object(voice11.Player,'ending',preserve):
        yield


def verify(base,proposed,target):
    before,clock,ppq=keyaudit.decode(legacy06.encode(base))
    data=keyaudit.decode(legacy06.encode(proposed))
    after,new_clock,resolution=data
    for key in ('key','registration','seed','bass','expanded'):
        if base[key]!=proposed[key]:
            raise ValueError('Changed '+key)
    if ppq!=resolution or clock!=new_clock:
        raise ValueError('Changed clock')
    cut=target['start']
    def previous(notes):
        return [(a,min(b,cut),m,h) for a,b,m,h in notes if a<cut]
    if previous(before)!=previous(after):
        raise ValueError('Changed earlier attack')
    if [n for n in before if n[-1]!=2]!=[n for n in after if n[-1]!=2]:
        raise ValueError('Changed left hand')
    if base['structure'][:-1]!=proposed['structure'][:-1]:
        raise ValueError('Changed earlier voicing')
    arrivals=proposed['round022']['details']['approaches']
    if (not any(r['event']==target['event'] and r['degree']==target['degree'] for r in arrivals)
        or any(r['faults'] for r in arrivals)):
        raise ValueError('Incomplete arrival')
    witness=constrain(base,proposed,data,cut)
    if not witness or not substitution15.verify(*data,witness['assignments']):
        raise ValueError('Earlier fingers required')
    proposed['fingering']=witness


def failed_seventh(packet,exc):
    # A rejected seed has no valid baseline performance. Demand the written
    # common tone and the ordered arrival before the ornament proposals.
    cfg=packet['config']
    req=cfg['round022']
    if (req['mode']!='cadence' or exc.args[:1]!=('No verified reading',) or
            cfg.get('passes',1)!=1 or cfg.get('finish') or cfg.get('bass') or
            len(exc.args[1])!=1 or exc.args[1][0]['stage']!='coverage'):
        return
    import figures
    from r022.cadence.policy import opportunities
    key=cfg.get('key','C')
    slots=[vars(s) for s in figures.read(cfg['text'],key)['slots']]
    targets=opportunities(dict(key=key,structure=slots),req.get('landings'))
    i=len(slots)-2
    row=targets.get(i)
    if not row or row['family']!='retained-seventh':
        return
    weak=exc.args[1][0].get('weak',[])
    if weak and all(r['slot']==i and r['pc'] in slots[i]['must'] for r in weak):
        return dict(row,slot=i)


def initial(packet,respond):
    """One bounded correction for measured under-coverage on a failed first solve."""
    config=packet['config']
    try:
        return solve(packet,respond),packet
    except ValueError as exc:
        if (config['round022']['mode']!='cadence' or exc.args[:1]!=('No verified reading',)
                or len(exc.args[1])!=1 or exc.args[1][0]['stage']!='coverage'):
            raise
        previous=exc.args[1][0]
        row=failed_seventh(packet,exc)
        slots=sorted({r['slot'] for r in previous.get('weak',())})
        options=config['rh_options']
        extra=sorted(set(slots)-set(options['omit']))
        if not row and not extra:
            raise
        try:
            if row:
                with retained(None,row):
                    candidate=handle(packet,respond)
                trace=candidate['round022']
                if any(r['faults'] for r in trace['details']['approaches']):
                    raise ValueError('Incomplete arrival')
                trace['reserved24']=dict(slot=row['slot'],previous=previous)
            else:
                options=dict(options,omit=sorted([*options['omit'],*extra]))
                packet=dict(packet,config=dict(config,rh_options=options))
                candidate=solve(packet,respond)
                candidate['round022']['coverage24']=dict(suppressed=extra,previous=previous)
        except (ValueError,AssertionError,legacy06.Rejected) as err:
            failed=dict(stage='coverage correction',passed=False,reason=str(err)[-400:])
            raise ValueError('No verified reading',[previous,failed]) from None
        return candidate,packet


def solve(packet,respond):
    base=handle(packet,respond)
    trace=base['round022']
    if trace['mode']!='cadence':
        return base
    for row in trace['details']['approaches']:
        if row['family']!='retained-seventh' or row['slot']+2!=len(base['structure']) or not row['faults']:
            continue
        record=dict(source=trace['sha256'],faults=row['faults'],event=row['event'],
                    source_grip=base['structure'][-1]['voicing'])
        config=packet['config']
        options=config['rh_options']
        omit=set(options['omit'])
        rank=row['slot']
        record['refusals']=[]
        # Spend the approach last. Try the same line, give up optional
        # activity on the arrival, then on the approach alone, then both.
        seen=set()
        for proposed in ((),(rank+1,),(rank,),(rank,rank+1),None):
            retry=proposed is None
            if retry:
                if not any(r['reason'] in ('Earlier fingers required','Changed earlier attack')
                           for r in record['refusals']):
                    continue
                proposed=()
            extra=tuple(i for i in proposed if i not in omit)
            if extra in seen and not retry:
                continue
            seen.add(extra)
            controls=dict(options,omit=sorted(omit.union(extra)))
            job=dict(packet,config=dict(config,rh_options=controls))
            try:
                with retained(base,row), (reach(base,row) if retry else nullcontext()):
                    candidate=handle(job,respond)
                if any(n['i'] in extra and n['hand']=='R' and n['kind'] not in
                       ('place','spread','resolution') for n in candidate['actions']):
                    raise ValueError('Free activity in a withdrawn slot')
                verify(base,candidate,row)
            except (ValueError,AssertionError,legacy06.Rejected) as exc:
                record['refusals'].append(dict(suppressed=list(extra),reach=retry,
                                               reason=str(exc)[:160] or 'native verification'))
            else:
                base=candidate
                trace=base['round022']
                trace['changed']=True
                record.update(selected=base['structure'][-1]['voicing'],suppressed=list(extra),reach=retry)
                break
        else:
            record['declined']=record['refusals'][-1]['reason']
        trace['arrival24']=record
        break
    return base

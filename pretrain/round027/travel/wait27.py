"""One private paired planning offer at a written ground return.

The candidate is opt-in and mechanical. No learned probabilities authorize it.
Call only under the reader's lock on an otherwise unmodified score reading.
"""
from contextlib import contextmanager
from math import ceil
from unittest.mock import patch

import play,keybed,legacy06,keyaudit,substitution15
from r024 import fixed24,arrival24
from r024.physical import physical24
from r025.anticipate import anticipate25
if __package__:
    from . import reassign
else:
    import reassign


def first_return(p):
    s=[r for r in p['structure'] if not r['part']]
    n=next((j for j,row in enumerate(s) if row['cycle']!=s[0]['cycle']),None)
    if n is None or n<3 or len(s)<2*n:
        return
    fields=('b','role','text','d','beat','part','pcs')
    if any(s[j+n]['cycle']!=s[n]['cycle'] or any(s[j][k]!=s[j+n][k] for k in fields) for j in range(n)):
        return
    return n


def inspect(p):
    t=p.get('round022',{})
    if (t.get('mode')!='cadence' or t['details']['approaches'] or
        any(k in t for k in ('arrival24','coverage24','reserved24'))):
        return
    event=first_return(p)
    if not event:
        return
    data=keyaudit.decode(legacy06.encode(p))
    posture=physical24.analyze(p,data,clauses=(event,))
    join=posture['joins'][event-1]
    i,cut,right=join['slot'],join['tick'],join['R']
    if (posture['summary']['unresolved_exact'] or join['obligations'] or right['held']
        or not right['valid_snapshot'] or right['late_fill'] or right['min_margin_ms'] is None
        or not 0<=right['min_margin_ms']<10 or right['gap_ms'] is None or not 0<=right['gap_ms']<45
        or len(right['after']) not in (2,3) or p['voicelines'][i]['action']!='base'):
        return
    current=[n for n in posture['contacts'] if n['event']==event and n['hand']=='R']
    if (len(current)!=len(right['after']) or any(n['slot']!=i or n['kind'] not in ('place','spread')
           or n['transfer'] for n in current)):
        return
    time=keyaudit.clock(data[1])
    mpb=p['trajectory'][event]['mpb']
    ticks=ceil((55-right['gap_ms'])*keybed.MS/mpb)
    if ticks<=0 or ticks*mpb>40*keybed.MS:
        return
    schedule={n['pitch']:n['tick']+ticks for n in current}
    if (len(schedule)!=len(current) or
        any(time(schedule[n['pitch']])-time(cut)>119*keybed.MS or
            time(n['end'])-time(schedule[n['pitch']])<120*keybed.MS for n in current)):
        return
    return event,i,cut,schedule,ticks,posture


@contextmanager
def offer(base,plan):
    event,slot,cut,schedule,ticks,_=plan
    native=keybed.Bed.commit
    perform=play.perform
    def pause(bed,events,i,end):
        if i!=slot:
            return native(bed,events,i,end)
        r=bed.right
        e=r.env
        if (r.a!=cut or r.b!=end or r.due or e.enter[i] or e.carry[i] or e.leave[i]
            or r.log[-1].get('action')!='base' or r.log[-1].get('handoff')):
            raise ValueError('Protected entry')
        seq=list(events)
        fresh=[(a,m,k) for a,u,m,h,k,_ in seq if h=='R']
        if (sorted(m for _,m,k in fresh)!=sorted(schedule) or
            any(k not in ('place','spread') or a>=schedule[m] for a,m,k in fresh)):
            raise ValueError('Changed proposal')
        r.log[-1]['wait27']=ticks
        return native(bed,[(schedule[m] if h=='R' else a,u,m,h,k,v) for a,u,m,h,k,v in seq],i,end)
    def clock(*args,**kw):
        return perform(*args,**dict(kw,clock33=[e['mpb'] for e in base['trajectory']]))
    with patch.object(keybed.Bed,'commit',pause),patch.object(play,'perform',clock):
        yield


def same_elsewhere(base,p,event,ticks):
    """Require that every emitted change is exactly the entrance delay."""
    def moved(n):
        if n['hand']=='R' and n['event']==event:
            return dict(n,on=(round(960*n['on'])+ticks)/960)
        return n
    actions=[moved(n) for n in base['actions']]
    if actions!=p['actions']:
        raise ValueError('Other attacks or releases changed')
    starts={(round(n['on']*960),n['m']) for n in base['actions']
            if n['hand']=='R' and n['event']==event}
    rows=[dict(n,tick=n['tick']+ticks)
          if n['track']==2 and (n['tick'],n['pitch']) in starts else n.copy()
          for n in base['fingering']['assignments']]
    rows.sort(key=lambda n:(n['tick'],n['end'],n['pitch'],n['track']))
    if not substitution15.verify(*keyaudit.decode(legacy06.encode(p)),rows):
        raise ValueError('Delay would change the finger path')
    p['fingering']=dict(p['fingering'],assignments=rows)


def validate(base,p,plan):
    event,slot,cut,schedule,ticks,original=plan
    if (base['structure']!=p['structure'] or base['counterpoint']!=p['counterpoint'] or
        base['cadential']!=p['cadential'] or base['bass']!=p['bass']):
        raise ValueError('Changed guide or cadence')
    data=keyaudit.decode(legacy06.encode(p))
    witness=fixed24.constrain(base,p,data,cut)
    if not witness:
        raise ValueError('Changed earlier finger')
    same_elsewhere(base,p,event,ticks)
    def keep(x):
        return ([n for n in x['actions'] if n['hand']=='L' or round(n['on']*960)<cut],
                anticipate25.commitments(x,cut))
    if keep(base)!=keep(p):
        raise ValueError('Changed committed action, release or transfer')
    current=physical24.analyze(p,data,clauses=(event,))
    guard=physical24.guard(original,current,event,strict=True)
    if not guard['passed'] or guard['lifts'] or current['summary']['unresolved_exact']:
        raise ValueError('Physical constraint '+str(guard['errors']))
    before=original['joins'][event-1]['R']
    after=current['joins'][event-1]['R']
    old=[n for n in original['contacts'] if n['track']==2 and n['event']==event]
    new=[n for n in current['contacts'] if n['track']==2 and n['event']==event]
    if (not after['breath'] or after['held'] or after['late_fill'] or before['after']!=after['after']
        or not 55-1e-6<=after['gap_ms']<57 or p['voicelines'][slot].get('wait27')!=ticks or
        sorted((n['tick']+ticks,n['pitch'],n['end'],n['kind']) for n in old)!=
        sorted((n['tick'],n['pitch'],n['end'],n['kind']) for n in new)):
        raise ValueError('Changed gesture, support or duration')
    if after['min_margin_ms'] is None or after['min_margin_ms']-before['min_margin_ms']<10:
        raise ValueError('Insufficient relief')
    for left,right in zip(original['joins'][event:],current['joins'][event:],strict=True):
        x,y=left['R']['min_margin_ms'],right['R']['min_margin_ms']
        if x is not None and y is not None and y<min(10,x):
            raise ValueError('Worse later travel')
    return dict(shift_ticks=ticks,margin_ms=[r['min_margin_ms'] for r in (before,after)],
                silence_ms=[r['gap_ms'] for r in (before,after)],keys=before['after'])


def plan(base,packet,respond,*,report=None):
    proposal=inspect(base)
    if not proposal:
        return base
    event,slot,cut,schedule,ticks,_=proposal
    rival=reassign.test(base,event)
    if not rival or rival['sufficient']:
        if report is not None:
            report.append(dict(selected=False,reason='Try a different finger first',rival=rival))
        return base
    try:
        with offer(base,proposal):
            p=arrival24.handle(packet,respond)
        log=validate(base,p,proposal)
    except (ValueError,AssertionError,legacy06.Rejected) as exc:
        if report is not None:
            report.append(dict(selected=False,reason=str(exc)[:160],rival=rival))
        return base
    t=p['round022']
    t['changed']=True
    t['wait27']=dict(log,selected=True,event=event,slot=slot,cut=cut,source=base['round022']['sha256'],rival=rival)
    if report is not None:
        report.append(t['wait27'])
    return p

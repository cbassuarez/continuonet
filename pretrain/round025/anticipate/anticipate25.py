"""One optional, prefix-locked anticipation inside the shared reader's job lock.

Replace the reader's import of initial only. The inherited solver still owns
every proposal, attack, clock interval, fingering and acceptance decision.
"""
from contextlib import contextmanager
from unittest.mock import patch

import fingers15
import keyaudit
import legacy06
import voice15
from r024 import arrival24


def commitments(p, start):
    """Earlier attacks retain even their full planned end, including silent transfers."""
    return {(n['tick'],n['track'],n['pitch']):n for n in p['fingering']['assignments']
            if n['tick']<start or n['track']!=2}


def opportunity(base):
    t=base.get('round022',{})
    prior=t.get('arrival24',{})
    if (t.get('mode')!='cadence' or prior.get('declined')!='Earlier fingers required'
        or prior.get('source')!=t.get('sha256')):
        return None
    for row in t['details']['approaches']:
        if (row['family']=='retained-seventh' and row['slot']+2==len(base['structure'])
            and 'held seventh' in row['faults'] and row['event']==prior['event']):
            return row
    return None


def orders(player, i, saved):
    """Schedule travel in a free support. All decisions precede the native finger check."""
    r=player
    a,b=r.a,r.b
    e=r.env
    if r.log[-1].get('action')=='bind' or r.log[-1].get('handoff'):
        return {}
    fixed=e.enter[i]|e.carry[i]|e.leave[i]
    targets=dict(zip(e.path[i],e.path[i+1],strict=True))
    out={}
    for n in r.kb.notes:
        tick,pitch=n['a'],n['m']
        if (n['hand']!='R' or n['u']!=b or pitch in fixed or pitch not in targets
            or (i,tick,pitch) in r.order15):
            continue
        if tick<a:
            # Substitution15 binds the recorded exchange to this note's full
            # length. Restore only its already committed release, never a new one.
            end=saved.get((tick,pitch))
            if end is None or not a<end<b:
                continue
        else:
            dest=targets[pitch]
            if (n['i']!=i or n['kind'] not in ('place','spread') or dest==pitch
                or pitch in e.carry[i+1] or dest in e.carry[i+1]):
                continue
            # Same reuse distance as fingers15._graph. One tick covers rounding.
            ms=24+abs(fingers15.pos(dest)-fingers15.pos(pitch))
            end=b-r.kb.ticks(ms/1000.)-1
            if r.kb.sec(end-tick)<.120 or end-tick<.21*(b-a):
                continue
        out[i,tick,pitch]=end
    return out


@contextmanager
def anticipate(base,target):
    """Use the native order15 release channel. No changes after feedback."""
    rank,cut=target['slot'],target['start']
    saved={(n['tick'],n['pitch']):n['end'] for n in base['fingering']['assignments']
           if n['track']==2 and n['tick']<cut and 'transfer' in n and n['transfer']['end']<=cut}
    native=voice15.Player.finger
    proposals=set()
    def prepare(r,i):
        if i!=rank or r.a!=cut or r.b!=target['join']:
            return native(r,i)
        extra=orders(r,i,saved)
        if not extra:
            return native(r,i)
        proposals.update((pitch,tick,r.b,end) for (_,tick,pitch),end in extra.items())
        with patch.object(r,'order15',r.order15|extra):
            return native(r,i)
    with patch.object(voice15.Player,'finger',prepare):
        yield proposals


def validate(base,candidate,target,omitted):
    arrival24.verify(base,candidate,target)
    start=target['start']
    if commitments(base,start)!=commitments(candidate,start):
        raise ValueError('Changed a committed contact or transfer')
    if base['round022']['sha256']==candidate['round022']['sha256']:
        raise ValueError('No audible contact change')
    if base['counterpoint']['required_motion']!=candidate['counterpoint']['required_motion']:
        raise ValueError('Changed an existing motion')
    if any(a['hand']=='R' and a['i'] in omitted
           and a['kind'] not in ('place','spread','resolution') for a in candidate['actions']):
        raise ValueError('Changed an omitted slot')
    decoded=keyaudit.decode(legacy06.encode(candidate))
    from r024.physical.physical24 import analyze
    if analyze(candidate,decoded)['summary']['unresolved_exact']:
        raise ValueError('Unresolved exact obligations')


def plan(base,packet,respond,*,report=None):
    """Try once on a final declined hold. Untouched readings return by identity."""
    row=opportunity(base)
    if row is None:
        return base
    trace=base['round022']
    prior=trace['arrival24']
    try:
        with arrival24.retained(base,row),anticipate(base,row) as scheduled:
            offer=arrival24.handle(packet,respond)
        validate(base,offer,row,packet['config']['rh_options']['omit'])
        contacts={(n['pitch'],n['tick'],n['end']) for n in offer['fingering']['assignments'] if n['track']==2}
        used=[q for q in offer['voicelines'][row['slot']].get('earlier15',())
              if tuple(q) in scheduled and (q[0],q[1],q[3]) in contacts]
        if not used:
            raise ValueError('No verified release order in the selected reading')
    except (ValueError,AssertionError,legacy06.Rejected) as exc:
        if report is not None:
            report.append(dict(selected=False,reason=str(exc)[:160]))
        return base
    now=offer['round022']
    now['changed']=True
    now['arrival24']=dict({k:v for k,v in prior.items() if k!='declined'},
                          selected=offer['structure'][-1]['voicing'],suppressed=[],reach=False)
    if 'coverage24' in trace:
        now['coverage24']=trace['coverage24']
    now['anticipate25']=decision=dict(selected=True,source=trace['sha256'],before=prior['declined'],
        event=row['event'],cut=row['start'],pinned=len(commitments(base,row['start'])),
        orders=used)
    if report is not None:
        report.append(decision)
    return offer


def initial(packet,respond):
    """Drop-in initial callback for the locked R024 reader."""
    base,same=arrival24.initial(packet,respond)
    return plan(base,same,respond),same

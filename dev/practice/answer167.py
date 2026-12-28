"""Optional R167 experiment on a free, quiet two-beat chord of a third refrain.

Only the ordinary player can create, place and verify the renewal. Install
around an unmasked ABACA read, in a single-threaded diagnostic process.
"""
from contextlib import contextmanager
from unittest.mock import patch


def earlier(p,i,state):
    """A2 keys in the current written window. Preserve the immediate hand."""
    from r106 import form106
    from r113 import passage113
    from r167 import named167
    cont=state['continuation']
    after=cont.get('after')
    if not after or cont.get('keep') is not None:return
    body=after['body']
    packet=body.get('strains',{})
    if packet.get('focus')!='A' or set(packet.get('recall',{}))!={'A','B','C'}:return
    prior=form106.past(cont)
    if len(prior.get('past',()))!=2:return
    score=passage113.shape(p.env)
    pairs=form106.statements(score)
    if len(pairs)!=1:return
    a,b=pairs[0]
    if not a<p.env.sl[i].event<b-1:return
    if form106.identity(score,a,b,form106.words(score))!=prior['score']:return
    start=form106.at(score,a)
    return named167.contacts(body,form106.at(score,b)-start,p.a-start,p.b-p.a)


def eligibility(p,i,events,state,check):
    from r083 import intent83
    from r054 import flow54
    e=p.env
    s=e.sl[i]
    r=p.log[-1]
    if not state or state['keep'] is not None or e.organ or not e.guarded:return 'instrument or section'
    if s.d!=2 or p.kb.sec(p.b-p.a)<1.24:return 'duration'
    if i in state['fixed'] or i in p.omit or i in p.deny15 or i in p.meter_mask or i in p.hide_rhythm or p.forced.get(i):
        return 'masked'
    if (not i or i+1>=len(e.sl) or i in p.kb.cad.starts or i in p.kb.cad.land or
        any(getattr(s,k,None) for k in ('terminal','to_end','arrival','approach','hemi','sixth19'))):
        return 'edge or cadence'
    if (s.part or e.score[s.event]['multi'] or s.role not in ('_','53','6','63') or
        e.carry[i] or e.enter[i] or e.leave[i] or p.hold_bass_run(i) or intent83.prior(i)):
        return 'obligation'
    flow,_=flow54.intent.get()
    if (flow or getattr(p,'window122',None) is not None or getattr(e,'retained143',None)
        or r.get('action')!='base' or any(r.get(k) for k in ('prior','simplified','rejection',
            'flow54','passage113','inside107','open_passage','grip04','mr04','speaking','renew117'))):
        return 'occupied'
    if any(q.get('speaking') for q in p.log[:-1]):return 'already answered'
    # A spread is one opening gesture. A later attack is an existing answer.
    edge=min(p.kb.ticks(.165),(p.b-p.a)//8)
    right=[(a,m,k) for a,u,m,h,k,_ in events if h=='R']
    if not right or any(a-p.a>edge or k not in ('place','spread') or m not in e.path[i] for a,m,k in right):
        return 'moving now'
    if any(n['u']>p.a and n['m'] not in e.path[i] for n in p.held):return 'unresolved'
    prior=earlier(p,i,state)
    if prior is None:return 'not third return'
    check['prior']=prior
    if len({m for _,m in prior})<2:return 'no prior chord'
    if any(t>edge for t,_ in prior):return 'prior motion'
    return 'offer'


@contextmanager
def policy(config,trace):
    """A single extra opportunity. Leave every pre-existing choice first refusal."""
    from r122 import speak122
    import reader
    if (config.get('form',{}).get('order')!=list('ABACA') or config['passes']!=1 or
        config['instrument']!='harpsichord' or config['florid']<=0 or
        any(config.get(k) for k in ('continuation','finish','light','hands','silent','rh_options'))):
        yield
        return
    before=speak122.before
    def answer(p,i,events):
        base=before(p,i,events)
        state=speak122._request.get()
        if not state or state['keep'] is not None:return base
        check=dict(i=i,event=p.env.sl[i].event,start=p.a,stop=p.b)
        trace.append(check)
        check['status']=eligibility(p,i,base,state,check)
        if check['status']!='offer':return base
        # A refused offer or a larger group leaves both hands and log intact.
        saved=[(n,n.copy()) for n in p.held]
        row=p.log[-1]
        log=row.copy()
        keep=False
        try:
            proposal=speak122.renew(p,i,base,state['level'])
            if proposal is None:
                check['status']='native decline'
                return base
            data=row['speaking']
            if len(data['groups'])!=1:
                check['status']='multiple groups'
                return base
            check.update(status='proposed',contacts=data['contacts'],lifts=data['lifts'])
            keep=True
            return proposal
        finally:
            if not keep:
                for n,old in saved:
                    n.clear()
                    n.update(old)
                row.clear()
                row.update(log)
    with reader._LOCK,patch.object(speak122,'before',answer):
        yield

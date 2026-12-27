"""Condition a single measured decision on completed, played upper pulses."""
from contextvars import ContextVar
from functools import wraps,lru_cache
from pathlib import Path
import json
import numpy as np
import keyaudit
from r024.ledger24 import fingerprint,evidence
from r043.rehearse43 import ordinary
from . import pulse98 as pulse,law98 as law,codec99

BAR_LIMIT=8
_context=ContextVar('pulse110',default=None)

@lru_cache(maxsize=1)
def weights():
    data=json.loads(Path(__file__).with_name('pulse108.json').read_bytes())
    return codec99.unpack(data)

def encode(low,upper):
    return (upper[0]<<17)|sum(x<<j for j,x in enumerate([*low,*upper[1:]]))

def decode(code):
    bits=[int(code>>j&1) for j in range(17)]
    return bits[:12],[code>>17,*bits[12:]]

def size(sig):
    if not sig or len(sig)!=2 or any(type(k)is not int for k in sig):return
    try:period,unit,_=pulse.signature(*sig)
    except ValueError:return
    return period,round(960*unit)

def validate(body):
    if not body or 'pulse110'not in body:return {}
    record=body['pulse110']
    if type(record)is dict and set(record)=={'meter','words','trim'}:
        sig=record['meter'];words=record['words']
        dim=size(sig)if type(sig)is list else None
        if (dim and type(record['trim'])is bool and type(words)is list and
            0<len(words)<=dim[0]*BAR_LIMIT and len(words)%dim[0]==0 and
            (not record['trim'] or len(words)==dim[0]*BAR_LIMIT)and
            all(type(k)is int and 0<=k<len(pulse.NAMES)<<17 for k in words)):
            return record
    raise ValueError('Damaged metrical history')

def history(sig):
    state=_context.get()
    if state and list(sig)==state.get('meter'):return state['words'],state['trim']
    return [],False

def observe(lower,upper,time,w,x):
    # Restrict attacks to the left of the cut. All upper releases clip to it.
    seconds=(time(x+w)-time(x))/960000000
    return pulse.foot(lower,x,w),pulse.hear(upper,x,w,.060*w/seconds)

def context(player,w):
    end=player.a
    lower=[(round(s['on']*960),round((s['on']+s['d'])*960),s['b'])
           for s in player.env.score if round(s['on']*960)<end+w]
    upper=[(n['a'],n['u'],n['m']) for n in player.kb.notes if n['hand']=='R'and n['a']<end]
    return lower,upper,keyaudit.clock(player.tempo15)

def predict(sig,period,cells,current,trim):
    v=weights()
    h=np.zeros(v['W'].shape[0],dtype=np.float32)
    hist=[]
    for k,(low,upper)in enumerate([*cells,(current,None)]):
        x=pulse.slot(*sig,k+period*int(trim),low)+pulse.context(period,hist)
        y,h=law.one(np.asarray(x,dtype=np.float32),h,v)
        hist.append(upper)
    return law.probabilities(y)

def forecast(player,sig,period,w):
    prior,trim=history(sig)
    lower,upper,time=context(player,w)
    # Keep at most eight previous bars and the complete part of this one.
    end=player.a
    n=end//w
    keep=BAR_LIMIT*period+n%period
    skip=max(0,len(prior)+n-keep)
    start=max(0,skip-len(prior))*w
    words=[decode(k)for k in prior[skip:]]
    words.extend(observe(lower,upper,time,w,x) for x in range(start,end,w))
    current=pulse.foot(lower,end,w)
    return predict(sig,period,words,current,trim or skip>0),len(words),max(0,len(prior)-skip)

def issue(p):
    trace=p['round024']
    join=trace.get('join29')
    sig=p.get('time_signature')
    dim=size(sig)
    if not dim or not join or not join.get('keep'):return p
    period,w=dim
    after=join['after']
    body=after['body']
    part=body['physical'];start=body['starts'][-1]
    length=part['cut']-start
    # A pickup or partial measure on a new request has no known first phase.
    if not length or length%(period*w):return p
    prev,trim=history(sig)
    lower=[(round(t*960),round((t+d)*960),m)for m,t,d,_ in p['bass'][:join['keep']]]
    upper=[(r['tick']-start,r['end']-start,r['pitch']) for r in part['rows']
           if r['tick']>=start and r['track']==2]
    clock=keyaudit.clock(part['tempo'])
    limit=BAR_LIMIT*period
    words=prev+[encode(*observe(lower,upper,lambda t:clock(t+start),w,x))
                for x in range(max(0,length-limit*w),length,w)]
    body['pulse110']=dict(meter=list(sig),words=words[-limit:],trim=trim or len(prev)+length//w>limit)
    validate(body)
    after['digest']=fingerprint(body)
    trace['evidence']=evidence(p)
    return p

def remember(read):
    @wraps(read)
    def call(*args,**kw):
        # Same decision for native, browser, and projected playback.
        enabled=ordinary(dict(kw,projection=None))
        state=None
        if enabled:
            from r029.join29 import state_of
            req=kw.get('continuation')or {}
            state=validate(state_of(req.get('after')))
        token=_context.set(state)
        try:
            p=read(*args,**kw)
            return issue(p)if enabled else p
        finally:_context.reset(token)
    return call

"""Attach closed observations to committed hands. Apply the fitted prior only
on an explicit, equal-written return, before sampling the free upper entry.
"""
from contextvars import ContextVar
from functools import wraps
import json,math

import keyaudit
from r024.ledger24 import canonical,evidence,fingerprint
from r025.returns import echo25
from r027 import memory27 as net
from r029.join29 import require,state_of

_active=ContextVar('earlier30',default=None)
WINDOW=16


def signature(s,meter):
    return [str(meter),int(s['local']),int(s['b']),str(s['bass']),str(s['text']),int(s['sig']),
            float(s['d']),float(s['beat']),str(s['role']),list(map(int,s['pcs'])),list(map(int,s['must']))]


def remember(p):
    log=p['round024']['join29']
    body=log['after']['body']
    physical=body['physical']
    origin=body['starts'][-1]
    cut=physical['cut']-origin
    clock=keyaudit.clock(physical['tempo'])
    total=log['keep'] or len(p['bass'])
    meter=echo25._meter(p,p['meter'])
    bass=[(round(t*960),m,clock(origin+round(t*960))) for m,t,*_ in p['bass'][:total]]
    bass.append((cut,0,clock(origin+cut)))
    attacks=[]
    played=set()
    for r in physical['rows']:
        if r['tick']<origin:
            continue
        k=r['tick']-origin
        if r['track']==2:
            attacks.append((k,r['pitch'],clock(r['tick'])))
        if r['track']==0:
            played.add((k,r['pitch']))
    slots=[s for s in p['structure'] if s['event']<total]
    guides={s['event']:s for s in slots}
    xs=net.observe(slots,meter,bass,attacks,total)
    # A rest or a split figure breaks the run. Ignore every preview attack.
    return [dict(written=signature(guides[i],meter),x=x)
            if x is not None and bass[i][:2] in played else None for i,x in enumerate(xs)]


def checked(prior):
    rows=prior.get('history30',[]) if prior else []
    require(type(rows) is list and len(rows)<=WINDOW,'Invalid performance history')
    decoded=[]
    for row in rows:
        if row is None:
            decoded.append(None)
            continue
        require(type(row) is dict and set(row)=={'written','x'} and type(row['written']) is list
                and len(row['written'])==11 and type(row['x']) is list and len(row['x'])==5,
                'Malformed observation')
        x=list(row['x'])
        if isinstance(x[4],str):
            x[4]=float(x[4])
        require(all(type(v) in (int,float) and math.isfinite(v) for v in x)
                and x[0] in (-.5,.5) and -3<=x[1]<=3 and x[2] in (0,1) and x[3] in (0,1)
                and -16<x[4]<16,'Invalid measured interval')
        decoded.append(dict(row,x=x))
    return decoded


def apply(self,i,head,z):
    cfg=_active.get()
    if cfg is None or head!=1 or len(z)!=3 or not self.pool20:
        return z
    env=self.env
    slot=env.sl[i]
    j=cfg['event']
    if slot.event!=j or i!=j or not echo25._free(self,i) or slot.d not in echo25._LENGTHS:
        return z
    if any(len(env.parts[k])!=1 for k in range(j+1)):
        return z
    meter=echo25._meter(env.tag,env.meter)
    if signature(vars(slot),meter)!=cfg['source']:
        return z
    notes=self.kb.notes[:self.initial]
    bass=[(n['a'],n['m'],n['onset']) for n in notes if n['bass']]
    require(len(bass)==j and self.a==self.kb.start,'Incomplete return prefix')
    bass.append((self.a,slot.b,self.kb.time))
    upper=[(n['a'],n['m'],n['onset']) for n in notes if n['hand']=='R']
    current=net.observe([vars(s) for s in env.sl[:i]],meter,bass,upper,j)
    xs=cfg['past']+current
    delta=net.score(xs,cfg['lag'],cfg['mode'])
    self.log[-1]['measured30']=dict(delta=delta,last=current,source_flag=int(xs[-cfg['lag']][0]+.5))
    return [z[0],z[1]-delta/2,z[2]+delta/2]


def check_result(base,trial,cfg):
    n=cfg['event']
    log=trial['voicelines'][n].get('measured30')
    require(log is not None,'No free matching return')
    for k in ('bass','instrument','registration','structure','seed'):
        require(base[k]==trial[k],'Changed score or registration')
    hand=lambda p:p['round024']['join29']
    require(hand(base)['pause_ms']==hand(trial)['pause_ms'],'Changed pause')
    def prefix(p):
        body=hand(p)['after']['body']
        w=body['physical']
        start=body['starts'][-1]
        stop=start+round(960*p['bass'][n][1])
        return (w['tempo'],w['cut'],start,
                sorted(canonical(r) for r in w['rows'] if r['tick']<stop),
                [r for r in p['actions'] if round(960*r['on'])<stop-start])
    require(prefix(base)==prefix(trial),'Changed earlier hand or clock')
    seen=remember(trial)
    require(all(seen[:n]) and [x['x'] for x in seen[:n]]==log['last'],'Closed observation changed')
    require(net.score(cfg['past']+log['last'],cfg['lag'],cfg['mode'])==log['delta'],'Unexpected recurrent score')
    return log


def replay(read,args,kw,continuation,prior,request,base):
    n,lag=request['event'],request['lag']
    count=continuation.get('keep') or len(base['bass'])
    require(0<n<count and n<lag,'Expected an interior position less than the lag')
    source=len(prior)+n-lag
    if source<0 or not all(prior[source:]):
        return base,dict(status='declined',reason='Missing contiguous measured history')
    cfg=dict(request,past=[None if r is None else r['x'] for r in prior],source=prior[source]['written'])
    token=_active.set(cfg)
    try:
        with echo25.matched(base):
            candidate=read(*args,continuation=continuation,**kw)
        log=check_result(base,candidate,cfg)
    except (ValueError,AssertionError) as ex:
        return base,dict(status='declined',reason=str(ex)[:150])
    finally:
        _active.reset(token)
    return candidate,dict(log,status='offered',entry=candidate['voicelines'][n]['entry14'])


def carry(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,continuation=None,projection=None,**kw):
            if continuation is None:
                return read(*args,projection=projection,**kw)
            require(type(continuation) is dict,'Expected a continuation')
            transfer=dict(continuation)
            request=transfer.pop('recall',None)
            prior=checked(state_of(transfer.get('after')))
            if request is not None:
                require(type(request) is dict and set(request)=={'event','lag','mode'}
                        and type(request['event']) is int and type(request['lag']) is int
                        and request['lag'] in (8,16) and request['mode'] in net.MODES,
                        'Expected a measured return at lag 8 or 16')
                require(projection is None and not kw.get('clauses') and not kw.get('breath') and
                        all(kw.get(k) is None for k in ('study','stroke','remember','pince','repeat','opening','upper')),
                        'Use a measured return on its own')
            with lock:
                base=read(*args,continuation=transfer,projection=projection,**kw)
                p=base
                report=None
                if request is not None:
                    p,report=replay(read,args,kw,transfer,prior,request,base)
                trace=p['round024']
                hand=trace['join29']
                history=(prior+remember(p))[-WINDOW:]
                body=hand['after']['body']
                # Match JSON.stringify on all integral timing and score fields.
                clean=json.loads(canonical(history),parse_float=lambda v:int(float(v)) if float(v).is_integer() else float(v))
                # Tiny log-duration floats use different exponent spellings in
                # Python and JSON.stringify. Keep their exact decimal spelling.
                for observation in clean:
                    if observation and 0<abs(observation['x'][4])<.0001:
                        observation['x'][4]=repr(observation['x'][4])
                body['history30']=clean
                hand['after']['digest']=fingerprint(body)
                if report is not None:
                    trace['measured30']=dict(report,request=dict(request),reference=base['round024']['sha256'])
                    hand['recall']=trace['measured30']
                trace['evidence']=evidence(p)
                return p
        return call
    return decorate

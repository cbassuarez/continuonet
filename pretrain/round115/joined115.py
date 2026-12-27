"""One pulse can straddle a real repeat. Use both halves only once heard."""
import keyaudit
from r024.ledger24 import fingerprint,evidence
from r110 import prefix110 as core


def check(body,record,period,w):
    phase=record['phase'];edge=record['edge'];words=record['words']
    if not (type(phase)is int and 0<phase<period*w and type(edge)is list and
            0<len(edge)<=w+1 and type(words)is list and type(record['trim'])is bool and
            0<len(words)<=period*core.BAR_LIMIT and
            all(type(k)is int and 0<=k<len(core.pulse.NAMES)<<17 for k in words)):return False
    # The first, incomplete pulse has no earlier half on the initial request.
    r=phase%w
    try:
        length=body['physical']['cut']-body['starts'][-1]
        if type(length)is not int or length<=0 or length%(period*w):return False
        if len(words)<min(core.BAR_LIMIT*period,length//w-int(r!=0)):return False
        if edge[-1][1]!=body['last']['b']:return False
    except (KeyError,IndexError,TypeError):return False
    if record['trim']:
        if len(words)!=period*core.BAR_LIMIT:return False
    elif (len(words)+int(r!=0))%period:return False
    if not all(type(x)is list and len(x)==2 and type(x[0])is type(x[1])is int
              and 35<=x[1]<=64 for x in edge):return False
    ticks=[a for a,m in edge]
    return (-r-1<=ticks[0]<=-r and ticks[-1]<0 and ticks==sorted(set(ticks))
            and (not r or len(ticks)==1 or ticks[1]>=-r))


def prior(body):
    state=core.validate(body)
    if 'phase' in state:
        return dict(state,physical=body['physical'])
    return state


def prefix(sig,phase,w,lower,upper,time):
    state=core._context.get()or {}
    r=phase%w
    if state.get('meter')!=list(sig) or state.get('phase')!=phase:
        return [],False,(-r)%w,time
    # Reconstruct at most one pulse at the join. The former upper voice,
    # releases, and clock come from the already signed, projected performance.
    old=state['physical']
    cut=old['cut']
    left=keyaudit.clock(old['tempo'])
    edge=state['edge']
    lower.extend((a,edge[j+1][0]if j+1<len(edge)else 0,m)for j,(a,m)in enumerate(edge))
    upper.extend((n['tick']-cut,n['end']-cut,n['pitch'])for n in old['rows']
                 if n['track']==2 and n['end']>=cut-r)
    def clock(x):
        if x>=0:return time(x)
        return time(0)+left(cut+x)-left(cut)
    return state['words'],state['trim'],-r,clock


def forecast(p,sig,period,w,phase):
    lower,upper,time=core.context(p,w)
    old,trim,first,clock=prefix(sig,phase,w,lower,upper,time)
    index=(p.a+phase)//w
    starts=range(first,p.a,w)
    keep=core.BAR_LIMIT*period+index%period
    skip=max(0,len(old)+len(starts)-keep)
    cells=[core.decode(k)for k in old[skip:]]
    carried=len(cells)
    cells.extend(core.observe(lower,upper,clock,w,x) for x in starts[max(0,skip-len(old)):])
    current=core.pulse.foot(lower,p.a,w)
    # The pulse just heard on the other side is real context, never padding.
    origin=(index-len(cells))%period
    return core.predict(sig,period,cells,current,trim or skip>0,origin),len(cells),carried


def issue(p,join,sig,period,w,phase):
    after=join['after'];body=after['body'];part=body['physical']
    start=body['starts'][-1]
    length=part['cut']-start
    clock=keyaudit.clock(part['tempo'])
    lower=[(round(t*960),round((t+d)*960),m)for m,t,d,_ in p['bass'][:join['keep']]]
    upper=[(r['tick']-start,r['end']-start,r['pitch'])for r in part['rows']
           if r['tick']>=start and r['track']==2]
    at=length-phase%w
    # Only the test "precedes the left boundary" needs the preceding bass.
    edge=[[max(a,at-1)-length,m]
          for a,b,m in lower if b>=at and a<b]
    old,trim,first,time=prefix(sig,phase,w,lower,upper,lambda x:clock(start+x))
    starts=range(first,at,w)
    limit=core.BAR_LIMIT*period
    words=old+[core.encode(*core.observe(lower,upper,time,w,x))for x in starts[-limit:]]
    body['pulse110']=dict(meter=list(sig),phase=phase,edge=edge,words=words[-limit:],
                           trim=trim or len(old)+len(starts)>limit)
    core.validate(body)
    after['digest']=fingerprint(body)
    p['round024']['evidence']=evidence(p)
    return p

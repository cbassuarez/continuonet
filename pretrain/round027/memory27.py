"""One causal recurrent contribution at a selected existing free entry."""
from bisect import bisect_right
from functools import lru_cache
from math import log2
from pathlib import Path
from struct import unpack_from
from r025.returns import returns25
from .track26 import Track,unpack

MODES=('full','recent','timing','prior-muted','cue-muted')


@lru_cache(maxsize=1)
def weights():
    """Signed byte tensors with one little-endian binary64 multiplier each."""
    raw=Path(__file__).with_name('state.bin').read_bytes()
    pos=0
    bundle={'width':16}
    for name,n in [('W',80),('G',80),('U',256),('v',16)]:
        scale,*values=unpack_from('<d%db'%n,raw,pos)
        bundle[name]=dict(scale=scale,q=values)
        pos+=8+n
    if pos!=len(raw):
        raise ValueError('Unexpected recurrent data')
    return unpack(bundle)


class History(Track):
    def __init__(self):
        self.width=16
        self.weights=weights()
        self.reset()


def observe(slots,meter,bass,attacks,event):
    """Rebuild only closed intervals. One split harmony clears all preceding state."""
    steps=[[] for _ in range(event)]
    for slot in slots:
        steps[slot['event']].append(slot)
    hits=[[] for _ in steps]
    for tick,key,onset in attacks:
        if tick>=bass[event][0]:
            continue
        # Attacks need not arrive in time order after a roll.
        k=bisect_right(bass,tick,0,event,key=lambda row:row[0])-1
        if k<0:
            raise ValueError('Attack precedes the opening bass')
        hits[k].append((key,(onset-bass[k][2])/960000))
    xs=[]
    for k,group in enumerate(steps):
        if len(group)!=1 or group[0]['part']:
            xs.append(None)
            continue
        s=group[0]
        duration=(bass[k+1][2]-bass[k][2])/960000
        written=returns25.written(s['d'],s['beat'],meter)
        flag=returns25.activity(bass[k][1],duration,hits[k])
        xs.append([flag-.5,*written[1:],log2(duration/(s['d']*1000))])
    return xs


def score(xs,lag,mode):
    if mode not in MODES:
        raise ValueError('Unknown recurrent control')
    net=History()
    start=len(xs)-4 if mode=='recent' else 0
    for k in range(start,len(xs)):
        mute=(mode=='timing' or mode=='prior-muted' and k<len(xs)-4
              or mode=='cue-muted' and k==len(xs)-lag)
        net.advance(xs[k],neutral=mute)
    return net.prior()


def apply(row,slots,meter,bass,attacks,cfg):
    # This replaces the old single-bit tilt. They must never be added together.
    mode=cfg['state']
    xs=observe(slots,meter,bass,attacks,row['event'])
    if ([int(r[0]+.5) for r in xs[-4:]]!=row['prediction']['recent_flags']
            or xs[-row['lag']][0]+.5!=row['observed']['flag']):
        raise ValueError('Recurrent observations differ from the return study')
    reset=max((i for i,x in enumerate(xs) if x is None),default=-1)
    correction=0. if cfg['hide'] else score(xs,row['lag'],mode)
    row['state']=dict(mode=mode,history=xs,reset=reset,correction=correction)
    row['tilt']=[0.,-correction/2,correction/2]
    return row


def protected(piece,notes,ppq):
    """Check actual crossing contacts at approaches, resolutions and the appended finish."""
    slots=piece['structure']
    n=sum(s['cycle']==0 and s['part']==0 for s in slots)
    bounds=[round(t*ppq) for m,t,*rest in piece['bass']]+[round(piece['length']*ppq)]
    events=set(range(n*len(piece['plans']),len(piece['bass'])))
    events.update(slots[c[k]]['event'] for c in piece['cadential']['cadences']
                  for k in ('approach','arrival'))
    for r in piece['round024']['details'].get('approaches',[]):
        events.update([r['event'],r['event']+1])
    return [(i,[note for note in notes if note[0]<bounds[i+1] and note[1]>bounds[i]])
            for i in sorted(events) if i+1<len(bounds)]

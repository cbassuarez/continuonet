"""A closing figure played by two free fingers over a sustained upper key."""
from contextlib import contextmanager
from contextvars import ContextVar

_ringing=ContextVar('ringing_key',default=None)

def proposals(piece,details,mode,explicit):
    """Extend only an incomplete request, using the grip we will really reach."""
    earlier=details.get('ending',{}).get('mode')
    if mode not in ('flourish','neighbor','combined')or earlier==mode:return
    slot=piece['structure'][-1]
    at=round(slot['t']*960)
    hold=[n['pitch'] for n in piece['fingering']['assignments']
          if n['track']==2 and n['tick']<at<n['end']]
    if len(hold)!=1 or hold[0]not in slot['voicing']:return
    choices=[mode]
    if not explicit and not earlier and mode!='neighbor':choices.append('neighbor')
    for kind in choices:
        if kind=='combined' or hold[0]==slot['voicing'][-1]:
            yield kind,(tuple(slot['voicing']),hold[0])

@contextmanager
def retain(grip):
    token=_ringing.set(grip)
    try:yield
    finally:_ringing.reset(token)

def choose(grip,fresh,held,mode):
    if not (len(held)==1 and len(fresh)==2 and len(set(grip))==3):return
    keep=held[0]['m']
    if _ringing.get()!=(tuple(grip),keep):return
    if keep not in grip or set(fresh)!=set(grip)-{keep}:return
    # When the top is already free, shorter ornaments are already possible.
    if keep!=grip[-1]and mode!='combined':return
    low,high=sorted(fresh)
    if mode=='combined' and not 3<=high-low<=9:return
    return [low,high]

def sweep(seed,i,keys,space,interval,oscillate):
    # Let the upper part shake only after both free notes have returned.
    pairs=3 if space>=2.48 else 2
    low,high=keys
    path=[low,high]*pairs
    gaps=[interval(seed,i,'combined',j)for j in range(len(path)-1)]
    return path,gaps+oscillate(4)

def verify(s,record,notes,ms):
    from r029.join29 import require
    info=record.get('tie68')
    if info is None:return
    grip=s['voicing']
    at=round(s['t']*960)
    steady=info['steady']
    keys=info['moving']
    require(len(keys)==2 and len(set(grip))==3 and steady in grip and
            keys==sorted(set(grip)-{steady}),'wrong closing grip')
    principal=record['principal']
    rank=grip.index(principal) if principal in grip else -1
    require(rank in (1,2)and principal==keys[1],'wrong closing part')
    aux=record['aux']
    require(1<=abs(aux-principal)<=2 and aux>grip[rank-1] and
            aux<=(grip[rank+1]-1 if rank==1 else min(84,grip[0]+12))
            and aux%12 not in s['pcs'],'crossed closing part')
    upper=[(t,u,m)for t,u,m,h in notes if h==2 and u>at]
    carried=[(t,u,m)for t,u,m in upper if t<at]
    times=record['times'];seq=record['pitches']
    require(len(carried)==1 and carried[0][2]==steady and ms(times[-1],carried[0][1])>=150,
            'lost ringing note')
    original=[(t,m)for t,u,m in record['original']]
    attacks=[(t,m)for t,u,m in upper if t>=at]
    require(len(original)==2 and sorted(m for t,m in original)==keys and
            sorted(attacks)==sorted(original+list(zip(times,seq,strict=True))),'changed closing entry')
    kind=record['mode']
    require(kind in ('neighbor','flourish','combined'),'wrong closing form')
    suffix=4 if kind=='combined'else len(seq)
    require(suffix in (2,4,6,10)and seq[-suffix:]==[aux,principal]*(suffix//2),'lost closing turn')
    if kind=='combined':
        count=len(seq)-4
        require(count in (4,6)and seq[:count]==keys*(count//2)and 3<=keys[1]-keys[0]<=9,
                'missing closing arpeggio')
        ends={(t,m):u for t,u,m in upper}
        require(all(ms(times[j+1],ends[times[j],keys[0]])>=20 for j in range(0,count,2)),
                'detached closing arpeggio')
    else:
        require((kind=='neighbor'and len(seq)==2)or(kind=='flourish'and len(seq)in (6,10)),'short closing turn')
    gaps=[ms(t,u)for t,u in zip(times,times[1:])]
    require(60<min(gaps)and max(gaps)<155 and all(x+y>=146 for x,y in zip(gaps,gaps[1:])),'irregular closing time')

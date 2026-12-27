"""Keep the last performed upper attacks independently of the physical reach of the hand."""
from r029.join29 import require,state_of
from r030 import measured30
from r024.ledger24 import evidence,fingerprint
from math import isfinite

BEAT=960
BAR=3*BEAT
EMPTY=((),(),frozenset())

def number(v):
    return type(v) is int or (type(v) is float and isfinite(v))

def written(w):
    require(type(w[0]) is str and type(w[2]) is int and 0<=w[2]<=127 and
            all(number(w[k]) for k in (6,7)),'Malformed bass timing or pitch')

def suffix(history,down):
    """Work backwards from a bar line as far as known unbroken bass permits."""
    edge=0
    reverse=[]
    for r in reversed(history):
        if r is None:break
        w=r['written']
        if w[0]!='3/4' or not 0<w[6]<=3 or not 0<=w[7]<3:break
        x=edge-round(w[6]*BEAT)
        if (x>=edge or x%BAR!=round(w[7]*BEAT) or (x,w[2])not in down or
                x//BAR!=(edge-1)//BAR):break
        reverse.append((x,edge,w[2]))
        edge=x
    return tuple(reversed(reverse))

def recent(body,width=None):
    phys=body['physical']
    end=phys['cut']
    start=end-width if width is not None else 0
    down=frozenset((r['tick']-end,r['pitch']) for r in phys['rows']
                   if r['track']==0 and r['tick']>=start)
    keys=tuple((r['tick']-end,r['end']-end) for r in phys['rows']
               if r['track']==2 and start<=r['tick']<end)
    return down,keys

def tail(keys,edge):
    # The earliest retained pulse can contain a key held from the previous beat.
    return tuple(sorted((max(x,edge-1),y)for x,y in keys if y>edge))

def restore(body,history,width):
    record=body['pulse72']
    require(type(record)is dict and set(record)=={'bass','right'} and
            body['stages']>1 and type(record['bass']) is list and type(record['right'])is list
            and 0<len(record['bass'])<len(history),'Invalid phrase memory')
    entries=record['bass'];keys=record['right']
    require(all(type(row)is list and len(row)==3 and all(type(t)is int for t in row)
                for row in entries),'Malformed earlier bass')
    low=tuple(map(tuple,entries))
    edge=low[0][0]
    require(low[-1][1]==-width and edge < -width,'Inconsistent preceding length')
    require(all(type(row)is list and len(row)==2 and all(type(t)is int for t in row)
                and edge-1<=row[0]<row[1]<=-width and row[1]>edge for row in keys)
                and keys==sorted(keys),'Malformed right-hand phrase')
    # The source is a checked physical schedule. Preserve simultaneous fingers.
    active=[]
    for x,y in keys:
        active=[u for u in active if u>x]
        require(len(active)<5,'Too many remembered fingers')
        active.append(y)
    down,now=recent(body,width)
    down=down.union((x,m)for x,y,m in low)
    full=suffix(history,down)
    require(len(full)>len(low) and full[:len(low)]==low,
            'Earlier phrase disagrees with written durations or bass')
    return full,tuple(map(tuple,keys))+tuple(sorted(now)),frozenset((x,m)for x,y,m in full)

def prefix(after):
    body=state_of(after)
    if not body:return EMPTY
    history=measured30.checked(body)
    if 'pulse72'in body:
        return restore(body,history,body['physical']['cut']-body['starts'][-1])
    down,keys=recent(body)
    bass=suffix(history,down)
    if not bass:return EMPTY
    return bass,tail(keys,bass[0][0]),frozenset((x,m)for x,y,m in bass)

def commit(piece,past):
    """Only a final, checked, still-open hand can supply sound to the next call."""
    join=piece['round024'].get('join29')
    if not join or not join['keep'] or not past[0]:return piece
    after=join['after']
    body=after['body']
    history=measured30.checked(body)
    if body['closed'] or len(history)<=join['keep']:return piece
    width=body['physical']['cut']-body['starts'][-1]
    down,now=recent(body,width)
    low=suffix(history,down.union((x-width,m)for x,y,m in past[0]))
    if not low or low[0][0]>=-width:return piece
    earlier=tuple(v for v in low if v[1]<=-width)
    if not earlier or earlier[-1][1]!=-width:return piece
    # A clipped or uncertain segment cannot stand in for a complete bar.
    if len(low)-len(earlier)!=join['keep'] or width%BAR:return piece
    shifted=tail(((x-width,y-width) for x,y in past[1]),earlier[0][0])
    body['pulse72']=dict(bass=list(map(list,earlier)),right=list(map(list,shifted)))
    full,keys,_=restore(body,history,width)
    require(full==low and keys==shifted+tuple(sorted(now)),'Earlier attacks changed at handoff')
    after['digest']=fingerprint(body)
    piece['round024']['evidence']=evidence(piece)
    return piece

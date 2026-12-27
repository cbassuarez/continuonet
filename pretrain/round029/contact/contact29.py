"""Prepare one incoming segment, locking every already committed key and finger.

Times are ticks at 960 PPQ. No global state, reader hooks or note changes.
"""
from copy import deepcopy
import fingers15
import keyaudit
import substitution15

PPQ=960
MS=1000*PPQ
MAX_STATES=4096
MAX_WORK=240000


class _Limited(Exception):
    pass


def _note(r):
    return r['tick'],r['end'],r['pitch'],r['track']


def _input(segment):
    cut=segment['cut']
    if type(cut) is not int or cut<=0:
        raise ValueError('Invalid cut')
    tempo=segment['tempo']
    if not tempo or tempo[0][0]!=0:
        raise ValueError('Missing tempo')
    last=-1
    for t,u in tempo:
        if not (type(t) is int and last<t<cut and type(u) is int and 0<u<=0xffffff):
            raise ValueError('Invalid tempo')
        last=t
    rows=segment['rows']
    for r in rows:
        a,b,m,h=_note(r)
        if (not all(type(x) is int for x in (a,b,m,h,r['finger'])) or
            not (0<=a<b<=cut and 0<=m<128 and h in (0,1,2)) or
            r['hand']!=('R' if h==2 else 'L') or r['finger'] not in fingers15.FINGERS):
            raise ValueError('Invalid contact')
        if 'transfer' in r:
            tr=r['transfer']
            if (h!=2 or not all(type(x) is int for x in (tr['start'],tr['end'],*tr['fingers']))
                or len(tr['fingers'])!=2 or tr['fingers'][0]!=r['finger'] or
                tr['fingers'][1] not in fingers15.FINGERS or abs(tr['fingers'][0]-tr['fingers'][1])!=1
                or not a<tr['start']<tr['end']):
                raise ValueError('Invalid transfer')
    return sorted(map(_note,rows)),tempo,PPQ


def _shift(row,start):
    n=dict(row,tick=row['tick']+start,end=row['end']+start)
    if 'transfer' in n:
        tr=n['transfer']
        n['transfer']=dict(tr,start=tr['start']+start,end=tr['end']+start)
    return n


def _join(p,s,delay,rows):
    # At 960000 microseconds per quarter one tick is exactly one ms.
    start=p['cut']+delay
    tempo=list(p['tempo'])
    if delay:
        tempo.append((p['cut'],MS))
    tempo.extend((start+t,u) for t,u in s['tempo'])
    return dict(rows=list(p['rows'])+[_shift(n,start) for n in rows],tempo=tempo,
                cut=start+s['cut'],start=start,pause_ms=delay,
                edits=sum(x!=y for x,y in zip(rows,s['rows'])))


def _valid(result):
    d=_input(result)
    return keyaudit.scan(*d)['passed'] and substitution15.verify(*d,result['rows'])


def _recent(p,side):
    if not p['rows']:
        return []
    time=keyaudit.clock(p['tempo'])
    end=time(p['cut'])
    contacts=[]
    for r in p['rows']:
        if r['hand']!=side or time(r['end'])+1100*MS<=end:
            continue
        a,b,m,_=_note(r)
        if 'transfer' in r:
            tr=r['transfer']
            contacts.append((time(a)-end,time(tr['end'])-end,m,r['finger']))
            contacts.append((time(tr['start'])-end,time(b)-end,m,tr['fingers'][1]))
        else:
            contacts.append((time(a)-end,time(b)-end,m,r['finger']))
    return contacts


def _wait(recent,attack,pitch,finger,orientation):
    """Exact lower bound for released predecessors. No keys overlap the cut."""
    need=0
    if attack<1100*MS:
        for onset,release,m,f in recent:
            if finger==f:
                travel=abs(fingers15.pos(m)-fingers15.pos(pitch))
                need=max(need,onset+120*MS,release+(24+travel)*MS)
            else:
                i,j=sorted((f,finger))
                span=orientation*(pitch-m)*(1 if f<finger else -1)
                cross=(0,0,5,4,3,1)[j] if i==1 else 2
                steps=max(0,-cross-span,span-fingers15.MAX[i][j]-1)
                need=max(need,release+8*steps*MS)
    return max(0,(need-attack+MS-1)//MS)


def _hand(p,s,side,limit,*,shortest):
    """DP over the incoming hand. The previous hand contributes fixed pair constraints."""
    orientation=1 if side=='R' else -1
    recent=_recent(p,side)
    clock=keyaudit.clock(s['tempo'])
    rows=s['rows']
    owners=sorted((k for k,r in enumerate(rows) if r['hand']==side),key=lambda k:_note(rows[k]))
    notes=[_note(rows[k]) for k in owners]
    if not notes:
        return 0,{}
    cuts=substitution15._options(notes,clock,MS,s['tempo']) if side=='R' else {}
    contacts=[]
    for j,(a,b,m,h) in enumerate(notes):
        if j in cuts:
            x,y=cuts[j]
            contacts.extend([((a,y,m,h),j,False),((x,b,m,h),j,True)])
        else:
            contacts.append(((a,b,m,h),j,False))
    contacts.sort()
    edges,last=fingers15._graph([n for n,_,_ in contacts],clock,MS,orientation)
    # First pass takes the lowest bottleneck at each frontier. The second
    # minimizes changed rows at the selected global delay, then exchanges and cost.
    live=[]
    states={(): (0,0,0,())}
    work=0
    for j,((a,b,m,h),owner,second) in enumerate(contacts):
        source=rows[owners[owner]]
        links=[]
        twin=None
        for k,table in edges[j]:
            if contacts[k][1]==owner:
                twin=live.index(k)
            else:
                links.append((live.index(k),table))
        if second and twin is None:
            raise ValueError('Missing transfer predecessor')
        busy=[]
        if second:
            active={}
            for k,i in enumerate(live):
                if contacts[i][0][1]<=a:
                    continue
                original=contacts[i][1]
                if original in active:
                    busy.append((active[original],k))
                active[original]=k
        waits={f:_wait(recent,clock(a),m,f,orientation) for f in fingers15.FINGERS}
        keep=[k for k,i in enumerate(live) if last[i]>j]
        future={}
        for key,(score,transfers,cost,path) in states.items():
            prior=tuple(key[k] for k in keep)
            old=key[twin] if second else None
            for f,delay in waits.items():
                work+=1
                if work>MAX_WORK:
                    raise _Limited
                if delay>limit:
                    continue
                move=second and old!=f
                if move and (abs(old-f)!=1 or any(key[u]!=key[v] for u,v in busy)):
                    continue
                value=cost
                for k,table in links:
                    charge=table[key[k]][f]
                    if charge<0:
                        break
                    value+=charge
                else:
                    changed=0
                    if second:
                        x,y=cuts[owner]
                        exchange=source.get('transfer')
                        same=(exchange is not None and (exchange['start'],exchange['end'])==(x,y)
                              and tuple(exchange['fingers'])==(old,f)) if move else exchange is None
                        changed=int(old!=source['finger'] or not same)
                    elif owner not in cuts:
                        changed=int('transfer' in source or source['finger']!=f)
                    rank=max(score,delay) if shortest else score+changed
                    state=prior+(f,) if last[j]>j else prior
                    offer=(rank,transfers+int(move),value,path+(f,))
                    if state not in future or offer<future[state]:
                        future[state]=offer
        if not future:
            return None
        if len(future)>MAX_STATES:
            raise _Limited
        live=[live[k] for k in keep]+([j] if last[j]>j else [])
        states=future
    optimum,_,_,path=states[()]
    if shortest:
        return optimum,{}
    chosen={}
    for (_,owner,second),finger in zip(contacts,path):
        k=owners[owner]
        if not second:
            chosen[k]=dict(rows[k],finger=finger)
            chosen[k].pop('transfer',None)
        elif chosen[k]['finger']!=finger:
            x,y=cuts[owner]
            pair=[chosen[k]['finger'],finger]
            tr=rows[k].get('transfer')
            if tr and (tr['start'],tr['end'],list(tr['fingers']))==(x,y,pair):
                chosen[k]['transfer']=tr
            else:
                chosen[k]['transfer']=dict(start=x,end=y,fingers=pair)
    return optimum,chosen


def solve(previous,incoming,max_ms=80):
    """Return the verified merged witness, or None. Input rows remain untouched.

    Prepare the first segment with previous=None. Reuse each result as previous.
    Incoming exchanges may be selected anew before commitment. Each altered
    incoming assignment counts once in edits, including a change of exchange.
    """
    try:
        if type(max_ms) is not int or max_ms<0:
            return None
        if previous is not None and not _valid(previous):
            return None
        p=previous if previous is not None else dict(rows=[],cut=0,tempo=[])
        data=_input(incoming)
        if not keyaudit.scan(*data)['passed']:
            return None
        original=incoming['rows']
        candidate=_join(p,incoming,0,original)
        if _valid(candidate):
            return deepcopy(candidate)
        limit=min(max_ms,1100) if previous is not None else 0
        needed=0
        for side in ('R','L'):
            result=_hand(p,incoming,side,limit,shortest=True)
            if result is None:
                return None
            needed=max(needed,result[0])
        # Key grouping can change at a seam. Check the exact scan, without
        # assuming it is monotone in the gap. Finger travel is monotone.
        for delay in range(needed,limit+1):
            raw=_join(p,incoming,delay,original)
            d=_input(raw)
            if not keyaudit.scan(*d)['passed']:
                continue
            if substitution15.verify(*d,raw['rows']):
                return deepcopy(raw)
            new=list(original)
            for side in ('R','L'):
                result=_hand(p,incoming,side,delay,shortest=False)
                if result is None:
                    return None
                for i,n in result[1].items():
                    new[i]=n
            merged=_join(p,incoming,delay,new)
            if not _valid(merged):
                return None
            return deepcopy(merged)
        return None
    except (_Limited,ValueError,TypeError,KeyError,IndexError,OverflowError):
        return None

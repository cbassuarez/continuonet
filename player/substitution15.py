"""Optional adjacent-finger substitutions on sustained right-hand keys.

A contemporary testable hypothesis, not a universal rule for early keyboards.
See https://www.harpsichord-method.com/touch/touch.pdf#page=3 regarding
Couperin and the limits of substitution in earlier repertories. The 350 ms
minimum, 40 ms dual contact and idle margins are editorial assumptions.
Only the original attack is heard. The second contact takes the depressed
key before the first finger leaves. Both fingers must fit with every other
contact, and neither finger is available for a different key during overlap.
No simultaneous substitutions or exact fingertip-depth model.
"""
from bisect import bisect_right
import fingers15 as base
from keyaudit import clock

def _slot(row,time,unit,tempo,center=None):
    a,b,p,h=row
    if h!=2 or time(b)-time(a)<=350*unit:return None
    ticks,periods=zip(*tempo)
    start=[time(u) for u in ticks]
    if center is None:center=(time(a)+time(b))//2
    def tick(stamp):
        k=bisect_right(start,stamp)-1
        return ticks[k]+(stamp-start[k])//periods[k]
    x=tick(center-20*unit);y=tick(center+20*unit)
    if (time(x)-time(a)<140*unit or time(b)-time(y)<140*unit or
        not 35*unit<=time(y)-time(x)<=45*unit):return None
    return x,y

def _options(rows,time,unit,tempo):
    # Avoid adding a new finger in the middle of a moving passage.
    starts=sorted(time(a) for a,b,p,h in rows if h==2)
    # A held octave may force the hand to change its anchor after the
    # upper voice lifts and before another one enters below (or vice
    # versa). Place the exchange inside that actual opening if present.
    right=sorted((time(a),time(b),p)for a,b,p,h in rows if h==2)
    cuts={}
    for i,row in enumerate(rows):
        z=_slot(row,time,unit,tempo)
        if z:
            a,b,p,h=row
            lo,hi=time(a),time(b)
            candidates=[]
            for start,end,q in right:
                if not lo<end<hi or abs(q-p)<8:continue
                nxt=bisect_right(starts,end-1)
                if nxt>=len(right):continue
                upcoming,_,new=right[nxt]
                if upcoming>=hi or (new-p)*(q-p)>=0 or upcoming-end<115*unit:continue
                flight=(24+abs(base.pos(new)-base.pos(p)))*unit
                center=max(end+25*unit,min((end+upcoming)//2,upcoming-flight-22*unit))
                trial=_slot(row,time,unit,tempo,center)
                if trial:candidates.append((abs(q-p),trial))
            if candidates:z=max(candidates)[1]
            x,y=z
            if bisect_right(starts,time(x)-35*unit)==bisect_right(starts,time(y)+35*unit):
                cuts[i]=z
    return cuts

def _right(rows,tempo,ppq):
    time=clock(tempo);unit=1000*ppq
    cuts=_options(rows,time,unit,tempo)
    if not cuts:return None,None
    # Split eligible holds into two overlapping contact intervals. Equal
    # fingers on both intervals mean no transfer and collapse to one note.
    contacts=[]
    for i,(a,b,p,h) in enumerate(rows):
        if i in cuts:
            x,y=cuts[i]
            contacts.extend([((a,y,p,h),i),((x,b,p,h),i)])
        else:contacts.append(((a,b,p,h),i))
    contacts.sort()
    expanded,owners=zip(*contacts)
    edges,last=base._graph(expanded,time,unit,1)
    states={(): (0,None)};active=[]
    for j,(a,b,p,h) in enumerate(expanded):
        adjacent=None;joins=[]
        for i,r in edges[j]:
            if owners[i]==owners[j]:adjacent=active.index(i)
            else:joins.append((active.index(i),r))
        # The two active contacts of another substitution preclude
        # a second simultaneous substitution.
        pairs=[];seen={}
        if adjacent is not None:
            for k,i in enumerate(active):
                if expanded[i][1]<=a:continue
                who=owners[i]
                if who in seen:pairs.append((seen[who],k))
                seen[who]=k
        keep=[k for k,i in enumerate(active) if last[i]>j]
        retain=last[j]>j
        future={}
        for key,(cost,path) in states.items():
            old=key[adjacent] if adjacent is not None else None
            rules=[r[key[k]] for k,r in joins]
            prior=tuple(key[k]for k in keep)
            for f in base.FINGERS:
                move=old is not None and f!=old
                if move and (abs(old-f)!=1 or any(key[u]!=key[v]for u,v in pairs)):continue
                score=cost+1000000*move
                for r in rules:
                    if r[f]<0:break
                    score+=r[f]
                else:
                    new=prior+(f,) if retain else prior
                    prev=future.get(new)
                    if prev is None or score<prev[0]:future[new]=(score,(path,f))
        if not future:
            affected=sorted({owners[k] for k in active}|{owners[j]})
            failure=base._failure('R',rows[owners[j]],'no_continuous_fingering',
                                  [rows[k] for k in affected])
            failure['after_transfer_search']=True
            return None,failure
        active=[active[k]for k in keep]
        if retain:active.append(j)
        states=future
    path=states[()][1];identities=[[] for _ in rows]
    for i in reversed(owners):
        path,f=path
        identities[i].append(f)
    out=[]
    for i,(a,b,p,h) in enumerate(rows):
        first,last=identities[i][-1],identities[i][0]
        item=dict(tick=a,end=b,pitch=p,track=h,hand='R',finger=first)
        if first!=last:
            x,y=cuts[i]
            item['transfer']=dict(start=x,end=y,fingers=[first,last])
        out.append(item)
    return out,None

def solve(notes,tempo,ppq):
    """Run the fixed-contact search, then retry eligible failures.
    A failed search always returns a dict with empty assignments.
    """
    notes=sorted(tuple(map(int,n)) for n in notes)
    d=base.solve(notes,tempo,ppq)
    if d['passed'] or any(f['hand']!='R' or f['reason'] in ('key_overlap','hand_crossing','span','grip','finger_count') for f in d['failures']):
        return d
    right,later=_right([r for r in notes if r[3]==2],tempo,ppq)
    if not right:
        if later and later['tick']>d['failures'][0]['tick']:d['failures']=[later]
        return d
    left=base.solve([r for r in notes if r[3]!=2],tempo,ppq)
    if not left['passed']:return d
    rows=sorted(right+left['assignments'],key=lambda r:(r['tick'],r['end'],r['pitch'],r['track']))
    return dict(passed=True,failures=[],assignments=rows)

def verify(notes,tempo,ppq,assignments):
    """Check one explicitly logged contact change per eligible key.
    Use the original verifier pairwise so both sides of each transfer
    independently meet the ordinary contact and travel constraints.
    """
    if all('transfer' not in a for a in assignments):return base.verify(notes,tempo,ppq,assignments)
    ordered=sorted(map(tuple,notes))
    assignments=sorted(assignments,key=lambda r:(r['tick'],r['end'],r['pitch'],r['track']))
    if [(r['tick'],r['end'],r['pitch'],r['track'])for r in assignments]!=ordered:return False
    time=clock(tempo);unit=1000*ppq
    cuts=_options(ordered,time,unit,tempo)
    contacts=[];busy=[]
    for i,(r,n) in enumerate(zip(assignments,ordered)):
        if not base.verify([n],tempo,ppq,[r]):return False
        if 'transfer' not in r:
            contacts.append((n,i,r));continue
        change=r['transfer']
        if not isinstance(change,dict) or not {'start','end','fingers'}<=change.keys():return False
        if not isinstance(change['fingers'],(list,tuple)) or len(change['fingers'])!=2:return False
        x=change['start'];y=change['end']
        if cuts.get(i)!=(x,y) or any(x<q and u<y for u,q in busy):return False
        busy.append((x,y))
        f,g=change['fingers']
        if f!=r['finger'] or g not in base.FINGERS or abs(g-f)!=1:return False
        a,b,p,h=n
        contacts.extend([((a,y,p,h),i,dict(r,end=y)),((x,b,p,h),i,dict(r,tick=x,finger=g))])
    live=[]
    for n,i,r in sorted(contacts):
        live=[z for z in live if z[0]+1100*unit>time(n[0])]
        for _,m,j,s in live:
            if i==j:continue
            if not base.verify([m,n],tempo,ppq,[s,r]):return False
        live.append((time(n[1]),n,i,r))
    return True

def test():
    # Conflict extracted from the evaded test, fixed quarter for clarity.
    n=[(33360,33600,70,2),(33425,33570,67,2),(33600,34445,69,2),
       (33600,34560,73,2),(33622,34382,64,2),(34560,39360,74,2),
       (34586,36943,65,2),(34620,36846,62,2)]
    t=[(0,740000)];q=960
    assert not base.solve(n,t,q)['passed']
    d=solve(n,t,q)
    assert d['passed'] and verify(n,t,q,d['assignments'])
    swaps=[r for r in d['assignments'] if 'transfer' in r]
    assert len(swaps)==1
    print('Verified adjacent transfer',swaps)
    assert swaps[0]['pitch']==73 and swaps[0]['transfer']['fingers']==[5,4]
    swaps[0]['transfer']['end']+=1
    assert not verify(n,t,q,d['assignments'])
    assert not solve([(0,900,60,2),(0,900,61,2),(0,900,72,2)],t,q)['passed']
    assert not solve(n,[(0,300000)],q)['passed']
    # B-flat3 takes over below a held D4 as its upper octave releases.
    pivot=[(0,1700,62,2),(10,925,74,2),(12,924,64,2),
           (1090,1698,58,2)]
    assert not base.solve(pivot,t,q)['passed']
    out=solve(pivot,t,q)
    assert out['passed'] and verify(pivot,t,q,out['assignments'])
    swap=out['assignments'][0]['transfer']
    assert 925<swap['start']<swap['end']<1090
    assert swap['fingers']==[1,2]
    print('Verified exchange after the octave lift',swap)
    swap['fingers']=[1,4]
    assert not verify(pivot,t,q,out['assignments'])
    simple=[(0,200,60,0),(0,500,67,2),(150,400,71,2)]
    d=solve(simple,t,q)
    assert d==base.solve(simple,t,q) and verify(simple,t,q,d['assignments'])
    # A later impossible chord must still fail when an earlier transfer worked.
    impossible=n+[(40000,40900,m,2) for m in [60,61,72]]
    later=solve(impossible,t,q)
    assert not later['passed'] and not later['assignments']
    assert later['failures'][0]['tick']==40000
if __name__=='__main__':test()

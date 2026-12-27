"""Verify every contact that can constrain the next one against one time map."""
def single(a,b,p,h,f,side):
    return (a>=0 and b>a and h in (0,1,2)and 0<=p<=127 and
        side==('R' if h==2 else 'L')and f in (1,2,3,4,5))

def verify(rows,time,ms):
    from fingers15 import MAX,pos
    # Sort by the same contact order as the pairwise witness checker. A
    # substitution is two halves of one note. Only those halves can overlap.
    ends={t:time(t) for n in rows for t in n[:2]}
    # Even for a move from 0 to 127 this exceeds the same-finger reuse
    # requirement (24 ms plus the key distance), the 120 ms reset and
    # all crossovers (8 ms per semitone). Keep the equality case as well.
    bound=1016*ms
    active=[]
    for a,b,p,h,f,side,j in rows:
        if not single(a,b,p,h,f,side):return False
        now=ends[a]
        active=[n for n in active if n[1]>=now-bound]
        for on,off,q,g,other,i in active:
            if i==j:continue
            if side!=other:
                if off>now and (q>=p if side=='R' else q<=p):return False
                continue
            gap=now-off
            if f==g:
                if now-on<120*ms or gap<(24+abs(pos(p)-pos(q)))*ms:return False
                continue
            left,right=(g,f) if g<f else (f,g)
            span=p-q if (side=='R')==(g<f) else q-p
            if gap<0:
                minimum=2 if (left,right)==(2,5) else 1
                if not minimum<=span<=MAX[left][right]:return False
            else:
                crossing={2:5,3:4,4:3,5:1}[right] if left==1 else 2
                allowance=gap//(8*ms)
                if not -crossing-allowance<=span<=MAX[left][right]+1+allowance:return False
        active.append((now,ends[b],p,f,side,j))
    return True

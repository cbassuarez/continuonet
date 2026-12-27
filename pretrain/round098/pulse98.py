"""Symbolic pulse observations. No future upper contact, no meter quantization of playback."""

NAMES=('silent','carried','lateEntry','single','earlyPair','evenPair',
       'latePair','thirds','unequalThree','four','many')
SIDES=('carriedIn','chord','retake','newOverRing','openAtEnd')
def signature(n,d):
    compound=n in (6,9,12)
    count=n//3 if compound else n
    if count not in (2,3,4) or d not in (2,4,8,16):raise ValueError('pulse')
    return count, (12 if compound else 4)/d,compound

def rhythm(phases,ring):
    t=sorted(set(phases))
    if not t:return int(ring)
    if t[0]>1:return 2
    if len(t)==1:return 3
    if len(t)==2:return 4 if t[1]<5 else 5 if t[1]<=7 else 6
    if len(t)==3:return 7 if abs(t[1]-4)+abs(t[2]-8)<=1 else 8
    return 9 if len(t)==4 else 10

def hear(notes,x,w,spread=0):
    """A completed pulse [x,x+w). A tie does not count twice.

    Bound all tests at the right edge. In performed history group the notes
    of a close spread by distance from its first key, never pairwise chaining.
    """
    notes=tuple(notes)
    end=x+w
    keys=sorted((a,min(b,end),m) for a,b,m in notes if a<end and b>x)
    before={m for a,b,m in keys if a<x}
    groups=[]
    for a,b,m in keys:
        if a<x:continue
        if not groups or a-groups[-1][0]>spread:groups.append((a,set()))
        groups[-1][1].add(m)
    phases=[min(11,round((a-x)*12/w))for a,k in groups]
    flag=rhythm(phases,bool(before))
    chord=any(len(k)>1 for _,k in groups)
    prior={m for a,b,m in notes if a<x<=b}
    retake=False
    for _,k in groups:
        retake|=bool(prior&k)
        prior.update(k)
    overlap=any(b>a and m not in k for a,k in groups for t,b,m in keys if t<a)
    side=[bool(before),chord,retake,overlap,any(b==end for a,b,m in keys)]
    return [flag]+list(map(int,side))

def foot(notes,x,w):
    """Floor at the boundary and written lower staff attacks in this pulse."""
    notes=tuple(notes)
    end=x+w
    prior=[m for a,b,m in notes if a<x<=b]
    old=min(prior,default=None)
    current=[m for a,b,m in notes if a<=x<b]
    root=min(current,default=None)
    starts={}
    for a,b,m in notes:
        if x<=a<end:starts[a]=min(starts.get(a,m),m)
    new=x in starts
    motion=root-old if root is not None and old is not None else None
    interior=[a for a in starts if a>x]
    return [int(k)for k in (new,root is None,not new and root is not None,
        bool(interior),len(interior)>1,any((a-x)*2<w for a in interior),
        any((a-x)*3>=2*w for a in interior),motion is None,
        motion==0,motion is not None and abs(motion)in (1,2),motion is not None and motion<0,
        motion is not None and abs(motion)>=5)]

def position(n,d,index):
    count,unit,compound=signature(n,d)
    j=index%count
    return [int(x)for x in (count==2,count==3,count==4,compound,unit<1,unit>1.5,
                j==0,j==1,j==2,j==count-1,index<count)]

def slot(n,d,index,bass):
    return position(n,d,index)+list(bass)

def cell(item):
    if item is None:return [0]*(len(NAMES)+len(SIDES))
    k,*flags=item
    assert len(flags)==len(SIDES)and 0<=k<len(NAMES)
    return [int(i==k)for i in range(len(NAMES))]+flags

def context(period,history):
    def prev(i):return history[-i]if len(history)>=i else None
    return cell(prev(1))+cell(prev(2))+cell(prev(period))

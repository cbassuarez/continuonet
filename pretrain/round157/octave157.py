"""A folded return to one end of a doubled grip, or reuse of an existing leap."""
from math import log,exp

def moves(line):
    return [abs(x-y)for x,y in zip(line,line[1:])]

def adjacent(steps):
    return sum(a==b==12 for a,b in zip(steps,steps[1:]))

def room(guide,changed):
    old=moves(guide)
    new=moves(changed)
    if any(d==0 or d>9 and d!=12 for d in new[3:-3]):return False
    if new.count(12)>old.count(12)or adjacent(new)>adjacent(old):return False
    if sum(new)>sum(old):return False
    for k in range(len(changed)-5):
        if len(set(changed[k:k+6]))<3:return False
    pairs=sum(len(set(changed[k:k+5]))<3 for k in range(len(changed)-4))
    return pairs<=int(12 not in old)

def replies(seq,a,b,vocab,forecast):
    from r064.guide64 import context
    from r064 import law64
    original=seq[a-4:b+4]
    seen=set()
    for pattern in vocab:
        reply=(pattern*((b-a)//len(pattern)+1))[:b-a]
        if reply in seen:continue
        seen.add(reply)
        delta=[j for j,(m,x)in enumerate(zip(seq[a:b],reply))if x!=m]
        if len(delta)<max(2,len(reply)//4):continue
        phrase=seq[a-4:a]+list(reply)+seq[b:b+4]
        if not room(original,phrase):continue
        v=seq[:a]+list(reply)+seq[b:b+2]
        first=a+delta[0];last=a+delta[-1]
        score=0.
        for j in sorted({first,first+1,last+1,last+2}):
            x=context(v[max(0,j-9):j])
            d=v[j]-v[j-1]
            # An octave is outside the movement forecast. Give it the
            # same neutral cost as having too little short-range history.
            p=forecast(x)[law64.family(x[-1],d)]if len(x)>=2 and 0<abs(d)<=9 else 1/3
            score+=log(max(.02,p))
        yield reply,exp(.38*score-.09*sum(max(0,d-6)for d in moves(phrase)[3:-3]))

def safe(guide,seq):
    if len(set(guide[:-2]))!=3 or max(guide[:-2])-min(guide[:-2])!=12:return True
    a,b=moves(guide),moves(seq)
    return (b.count(12)<=a.count(12)and adjacent(b)<=adjacent(a)and sum(b)<=sum(a)and
            all(len(set(seq[i:i+6]))>=3 for i in range(1,len(seq)-7)))

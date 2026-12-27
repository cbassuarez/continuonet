"""A physical whole step in one rank remains down while the other fingers can return."""
from keybed import tick
import cadence9

def stepped(p,i):
    e=p.env
    a,b=e.sl[i-1:i+1]
    u,v=e.path[i-1:i+1]
    root=b.b%12
    third=(b.degrees.get(3,-1)-root)%12
    if (a.role!='6' or a.b!=b.b+1 or a.cycle!=b.cycle or a.event==b.event
        or third not in (3,4)or {(m-root)%12 for m in v}!={0,third,7}):return False
    x=tick(b.t)
    for kind,rank,m,n in cadence9.motions(a,b,u,v):
        if kind!='upper_step'or n not in e.enter[i]:continue
        if not any(k['hand']=='R'and k['m']==m and k['u']==x for k in p.kb.notes):continue
        if any(k['hand']=='R'and k['m']==n and k['a']==x for k in p.kb.notes):return True
    return False

"""A bound rank keeps its full value. The other two keys have different duties."""
from keybed import tick

def bound(p,i,held,left,right):
    e=p.env
    j,m=getattr(e,'retained143',(None,None))
    if i!=j or e.carry[i]!={m}or e.leave[i]or len(held)!=3:return False
    prior=p.log[i].get('prior')
    if not prior:return False
    rank,key=prior
    row=p.log[i-1]
    if (e.enter[i]!={key}or m==key or row.get('action')!='bind' or
        row.get('rank')!=rank or not row.get('keys')or row['keys'][-1]!=key
        or e.path[i][rank]!=key):return False
    notes={n['m']:n for n in held}
    return (notes[m]['a']<tick(e.sl[i-1].t)and notes[m]['u']>left+(right-left)//5
            and notes[key]['a']==left and notes[key]['u']>left+(right-left)//5)

def possible(p,i,contacts,free,gate):
    if not gate or len(free)!=2 or gate[0]not in free:return False
    prev=p.log[-1].get('prior')
    return (prev and prev[1]not in free and set(contacts)==set(free)|{prev[1]}
            and p.env.enter[i]=={prev[1]}and contacts[prev[1]][0]==p.a
            and contacts[gate[0]][0]<tick(p.env.sl[i-1].t))

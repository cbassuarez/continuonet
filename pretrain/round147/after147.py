"""An internal seventh has an exact attack and a minimum overlap at the change."""
from keybed import MS,tick
from r141 import landing141

def release(p,i,contacts,life):
    if not landing141.landing(p,i):return
    e=p.env
    j,m=getattr(e,'retained143',(None,None))
    if (i!=j or e.carry[i]!={m} or m not in e.leave[i-1]or m not in contacts or m not in life
        or m in e.leave[i]|e.enter[i]or m in e.carry[i+1]or len(contacts)!=3):return
    a,b,on,at=contacts[m]
    if (at is not None or a<tick(e.sl[i-1].t)or a>=p.a or b>p.b
        or m%12!=e.sl[i].b%12 or p.kb.sec(p.b-p.a)<3.5):return
    last=max(pos for pos,_,_,_ in contacts.values())
    first=max(p.a+(p.b-p.a)//5+1,last+p.kb.ticks(.620),p.a+p.kb.ticks(.960))
    wait=(on+life[m]*MS-p.kb.abs(p.a))/(1000*MS)
    if wait>0:first=max(first,p.a+p.kb.ticks(wait)+1)
    if p.kb.sec(b-first)>.95:return m,first

def available(gate,m,at):
    return not gate or gate[0]!=m or at>=gate[1]

"""Remember the finger spread of the very next grip, never its releases."""
from keybed import MS,tick

def remember(hand,later):
    j,m=getattr(hand.env,'retained143',(None,None))
    if j not in later or j+1>=len(hand.env.sl):return
    i=j+1
    row=hand.log[i]
    if row.get('action')!='base'or row.get('prior')or row.get('speaking'):return
    s=hand.env.sl[i]
    if s.part or getattr(s,'terminal',False)or hand.env.score[s.event]['multi']:return
    onset=tick(s.t)
    grip=tuple(hand.env.path[i])
    strikes=[n for n in hand.kb.notes if n['hand']=='R'and n['i']==i]
    if len(strikes)<2 or len(strikes)!=len(grip):return
    if sorted(n['m']for n in strikes)!=list(grip)or any(n['kind']!='spread'for n in strikes):return
    import keyaudit
    clock=keyaudit.clock(hand.tempo15)
    if any(not 0<=clock(n['a'])-clock(onset)<=210*MS for n in strikes):return
    return i,grip,{n['m']:n['a']for n in strikes}

def propose(p,i,events):
    e=p.env
    earlier=getattr(e,'entrance152',None)
    if not earlier or earlier[0]!=i or tuple(e.path[i])!=earlier[1]:return events
    hand=p.log[-1]
    if (hand.get('action')!='base'or hand.get('prior')or hand.get('speaking')or
        e.carry[i]or e.enter[i]or not p.log[i-1].get('speaking')):return events
    old=earlier[2]
    pairs=[v for v in events if v[3]=='R']
    if len(pairs)!=len(old)or {v[2]for v in pairs}!=set(old):return events
    if any(name!='spread'or p.kb.sec(abs(old[m]-a))>.125 or
           old[m]<p.a or p.kb.sec(b-old[m])<.070 for a,b,m,h,name,must in pairs):return events
    if all(old[m]==a for a,b,m,h,k,r in pairs):return events
    hand['entrance152']=sorted(old.items())
    return [((old[m]if h=='R'else a),b,m,h,k,r)for a,b,m,h,k,r in events]

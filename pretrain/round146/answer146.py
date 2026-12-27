"""Before a written 7/6/3 resolves, offer fresh sound on the moving pair."""
from r117 import renew117
from r034 import commit34

def room(p,i,events,state):
    if not state or i in state['fixed']:return
    e=p.env
    j,m=getattr(e,'retained143',(None,None))
    if e.organ or i+1!=j or m not in e.leave[i]or m not in e.carry[j]:return
    if (p.kb.sec(p.b-p.a)<2.75 or p.forced.get(i) or i in p.meter_mask or i in p.hide_rhythm
        or getattr(e.sl[i],'hemi',0)or e.enter[i]or e.carry[i]or e.score[e.sl[i].event]['multi']):return
    row=p.log[-1]
    if (row.get('action')!='base'or row.get('prior')or row.get('simplified')
        or row.get('passage113')or row.get('flow54')or row.get('rejection')):return
    notes=[n for n in events if n[3]=='R']
    pair=[n for n in notes if n[2]!=m]
    if len(pair)!=2 or {n[2]for n in pair}!=set(e.path[i])-{m}:return
    if any(n['m']!=m and n['u']>p.a for n in p.held):return
    if e.leave[i]!={m}:return
    life=renew117.levels()
    fixed=commit34.promises(p.log)
    if any(a<p.a or p.kb.sec(a-p.a)>.32 or k not in life or
           name not in ('place','spread')or fixed.get((a,k),0)>p.a or
           p.kb.sec(p.b-u)>.32 for a,u,k,_,name,_ in pair):return
    if not any(p.kb.sec(p.b-a)>life[k]/1000+.75 for a,u,k,_,name,_ in pair):return
    # Use the existing amount and omission policy as for any other long chord.
    f=state['level']
    return min(f,.15+.6*f)if i in p.omit else f

def offer(p,i,events,state,renew):
    amount=room(p,i,events,state)
    if not amount:return
    trial=renew(p,i,events,amount)
    if trial is None:return
    p.log[-1]['speaking']['approach146']=True
    return trial

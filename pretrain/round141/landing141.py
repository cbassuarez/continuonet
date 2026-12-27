"""Offer an ordinary free-finger return after an otherwise motionless cadence."""
from keybed import MS,tick
import keyaudit
from r054 import flow54
from r083 import intent83
from r106 import section106
from r117 import renew117
from r123 import change123

def landing(p,i):
    return i in getattr(p.env,'landing141',())

def slots(p,state,previous):
    e=p.env
    if not state or e.organ or not e.guarded or not p.kb.cad or not e.tag.get('time_signature'):
        return ()
    if not p.kb.cad.land or any(i not in p.kb.cad.land for i in previous):return ()
    keep=state['keep']
    flow,_=flow54.intent.get()
    clock=keyaudit.clock(p.tempo15)
    found=[]
    for i in sorted(p.kb.cad.land):
        if not 0<i<len(e.sl)-1 or i in state['fixed']:continue
        if previous and i not in previous:continue
        s=e.sl[i];row=p.log[i]
        if (s.part or s.role not in ('_','53')or s.d<max(3,e.meter)
            or getattr(s,'arrival',None)not in ('half','evaded')
            or (keep is not None and s.event>=keep)
            or e.score[s.event]['multi'] or e.carry[i] or i in p.kb.cad.starts
            or row.get('action')!='base' or row.get('prior')or row.get('speaking')
            or row.get('passage113')or row.get('flow54')or row.get('rejection')
            or (row.get('simplified')and i not in previous) or p.forced.get(i)
            or i in p.meter_mask or i in p.hide_rhythm or getattr(s,'hemi',0)
            or getattr(s,'sixth19',None)or getattr(s,'terminal',False)
            or getattr(s,'to_end',False)or p.hold_bass_run(i)or intent83.prior(i)
            or change123.repeated(e,i,keep)):continue
        if flow:
            run=section106.locate(flow,s.event)
            if run and run['event']<=s.event<run['event']+run['count']:continue
        left=tick(s.t);right=left+tick(s.d)
        held=[n for n in p.kb.notes if n['hand']=='R'and n['a']<right and n['u']>left]
        keys={n['m']for n in held}
        if keys!=set(e.path[i])or len(held)!=len(keys)or len(keys-e.enter[i]-e.leave[i])<2:continue
        life=renew117.levels()
        if any(n['m']not in life or n['m']%12 not in s.pcs or
               clock(n['a'])>clock(left)+550*MS for n in held):continue
        if clock(right)-clock(left)<2800*MS:continue
        # Require room for the gesture even after the last key has fallen away.
        end=max(min(clock(n['u']),clock(n['a'])+life[n['m']]*MS) for n in held)
        if clock(right)-end<900*MS:continue
        found.append(i)
    return tuple(found)

def delay(p,i,contacts,first):
    if not landing(p,i):return first
    last=max(a for a,b,at,j in contacts.values())
    return max(.84,p.kb.sec(last-p.a)+.67,first)

def ready(p,i,contacts,gestures):
    if not landing(p,i):return True
    last=max(a for a,b,at,j in contacts.values())
    return (p.kb.sec(min(t-gap for t,m,gap in gestures)-last)>=.45 and
            all(m not in p.env.enter[i]|p.env.leave[i]for _,m,_ in gestures))

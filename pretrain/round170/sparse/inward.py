"""An offline pitch substitution inside an already placed return.

No voice, onset or lift may be added. Record an alternative only when
the original physical window exists. No edits to an issued performance.
"""
from random import Random
from collections import Counter
from shapes import shapes,unit
import couple170
from r122 import speak122
from r034 import commit34
from r121 import phrase121
import grips04

audit=Counter()

def repeated(ks):
    return sum(a==c and b==d and a!=b for a,b,c,d in zip(ks,ks[1:],ks[2:],ks[3:]))

def repeated_earlier(p,i,sign):
    for r in p.log[max(i-4,0):i][::-1]:
        keys=r.get('keys',())
        if len(keys)<3:continue
        j=r.get('slot')
        used={(n['a'],n['m']) for n in p.kb.notes if n['hand']=='R' and n['i']==j}
        for k in range(len(keys)-3,-1,-1):
            a,b,c=keys[k:k+3]
            if a==c and unit(a,b)and all((t,m)in used for t,m in zip(r['onsets'][k:k+3],keys[k:k+3])):
                return sign*(b-a)>0
    earlier=phrase121.earlier(p,i)
    if earlier:
        notes=[m for t,m in earlier[1]]
        return any(a==c and unit(a,b) and sign*(b-a)>0 for a,b,c in zip(notes,notes[1:],notes[2:]))
    return False

def offer(p,i,events,role):
    e=p.env;kb=p.kb;s=e.sl[i];row=p.log[-1]
    state=speak122._request.get()
    if (not state or state['level']!=1 or i in state['fixed'] or not e.guarded or e.organ
        or row.get('action')not in ('line','bind')or not row.get('keys') or not row.get('onsets')
        or not .55<=kb.sec(p.b-p.a)<=2.46):return
    keys=row['keys'];steps=row.get('steps');on=row['onsets']
    if not steps or len(keys)!=len(steps)or len(keys)!=len(on):return
    choices=list(shapes(row))
    if not choices:return
    if i in kb.cad.starts or i in kb.cad.land or getattr(s,'approach',None)or getattr(s,'arrival',None):
        audit['cadential']+=1
        return
    if (getattr(p,'window122',None)is not None or s.role not in ('_','53','6','63') or s.part or e.score[s.event]['multi']
        or i+1>=len(e.sl)or i in p.omit or i in p.deny15 or i in p.level or i in p.meter_mask or i in p.forced
        or i in p.hide_rhythm or p.without_time or p.clock=='off'or kb.memory.feel=='straight'
        or getattr(e,'retained143',None)or getattr(e,'entrance152',None) or getattr(e,'space127',None)
        or getattr(s,'terminal',False)or getattr(s,'to_end',False)or getattr(s,'hemi',0)or getattr(s,'sixth19',None)
        or row.get('simplified')or set(row)&{'handoff','mr04','grip04','clausula09','inside107','dance119','flow54','quiet83','speaking','room92','retrieved'}
        or state['keep']is not None and s.event>=state['keep']):return
    protected=set(e.enter[i])|e.carry[i]|e.leave[i]
    if row.get('prior'):protected.add(row['prior'][1])
    promises=commit34.promises(p.log)
    idx={(a,m):j for j,(a,u,m,h,k,r)in enumerate(events)if h=='R'}
    proposals=[]
    for form,h,j,c in choices:
        if role=='placed' and row.get('type')=='diminution':continue
        if role=='passing' and row.get('type')!='diminution':continue
        home=keys[h];old=keys[j]
        if (home not in e.path[i]or home%12 not in s.pcs or home in protected or old in protected
            or old%12 in s.pcs or c is not None and keys[c]%12 in s.pcs or not unit(home,old)):continue
        sign=1 if old>home else -1
        if form=='echo' and not repeated_earlier(p,i,sign):continue
        audit['possible-'+form]+=1
        tones=couple170.tones(s,e.path[i],home)
        if not tones or -sign not in tones:continue
        dest=tones[-sign]
        if dest in protected or dest in e.enter[i+1] or dest==e.sl[i+1].b:continue
        if abs(steps[j]-steps[h])!=1 or (steps[j]-steps[h])*sign<0:continue
        shift={j:(dest,steps[h]-sign)}
        if c is not None:shift[c]=(home,steps[h])
        # All touched notes are strictly interior to this line. A binding
        # endpoint belongs to the next bass and stays exactly where it was.
        last=len(keys)-1-int(row['action']=='bind')
        if min(shift)<1 or max(shift)>=last:continue
        proposed=list(events);alter=list(keys);movement=list(steps)
        changes=[]
        for x,(m,k)in sorted(shift.items()):
            n=idx.get((on[x],keys[x]))
            if n is None:break
            t,u,q,hand,kind,must=events[n]
            if q in protected or t<=p.a or u>=p.b or promises.get((t,q),0)>t:break
            if m%12 not in s.pcs and kb.sec(u-t)>.181:break
            if any(a<u and t<b and y!=n and H=='R' and abs(r-m)<2
                   for y,(a,b,r,H,*_)in enumerate(events)):break
            if any(v['u']>t and abs(v['m']-m)<2 for v in p.held):break
            proposed[n]=(t,u,m,hand,kind,must)
            alter[x]=m;movement[x]=k
            changes.append((t,u,q,m))
        else:
            if repeated(alter)>repeated(keys):continue
            if any(not unit(alter[x],alter[x+1]) for x in range(min(shift)-1,max(shift)+1)):continue
            if not grips04.feasible(p,i,proposed):continue
            audit['proved-'+form]+=1
            proof=dict(form=form,kind=row.get('type'),family=row.get('family'),changes=changes,original=keys,
                       now=type(keys)(alter),old_steps=steps,new_steps=type(steps)(movement),source=tuple(events),
                       proposal=tuple(proposed),slot=i,begin=p.a,end=p.b)
            # A real repeated cell comes first. Favor a short gesture if
            # the full phrase presents two otherwise equivalent choices.
            ranking=(form in ('shake','echo'),form=='repeat',-len(keys),
                     Random(f'return/{p.env.seed}/{i}/{j}').random())
            proposals.append((ranking,proof))
    if proposals:
        if not hasattr(p,'possible_inner'):p.possible_inner={}
        rank,proof=max(proposals,key=lambda pair:pair[0])
        p.possible_inner[i]=(rank,row,proof)

def realize(p,i,events,spec):
    if i!=spec['slot']or tuple(events)!=spec['source']:return events
    row=p.log[-1]
    if (row.get('keys')!=spec['original'] or row.get('steps')!=spec['old_steps'] or
        row.get('type')!=spec['kind'] or row.get('family')!=spec['family']):return events
    plan=list(spec['proposal'])
    if not grips04.feasible(p,i,plan):return events
    row['sparse_inner']={k:v for k,v in spec.items()if k not in ('source','proposal')}
    row['keys']=spec['now'];row['steps']=spec['new_steps']
    if spec['form']=='shake':
        # The same prefix can instead finish with the existing contrary
        # neighbor route. Preserve the forecast of the original choice.
        fork=row['fork'];n=fork['prefix']-2
        row['sparse_inner']['offered']=fork
        row['fork']=dict(fork,chosen='back',prefix=n)
        row['timing']=dict(row['timing'],prefix_gaps=row['timing']['prefix_gaps'][:n-1])
    elif spec['form']=='echo' and spec['kind']in ('lower','upper'):
        row['type']='upper' if spec['kind']=='lower'else 'lower'
    return plan

def targets(hand):
    choices=[(rank,spec)for i,(rank,r,spec)in getattr(hand,'possible_inner',{}).items()
        if i<len(hand.log)and hand.log[i]is r]
    if choices:return max(choices,key=lambda pair:pair[0])[1]

def install(env,spec):
    env.try_inner=spec
    audit['rehearsals']+=1

def preserves(old,new,spec,parent,check):
    i=spec['slot'];a=spec['begin'];b=spec['end']
    if not new.right.log[i].get('sparse_inner')or old.right.env.path!=new.right.env.path:return False
    expected={(t,u,m):n for t,u,m,n in spec['changes']}
    def pulse(kb,before):
        out=[]
        for r in kb.notes:
            t,u,m=r['a'],r['u'],r['m']
            note=expected.get((t,u,m),m)if before and r['hand']=='R'and r['i']==i else m
            out.append((t,u,note,r['hand'],r['kind'],r['i']))
        return sorted(out)
    if pulse(old,True)!=pulse(new,False):audit['later']+=1;return False
    def locked(w):
        return sorted((r['tick'],r['end'],r['pitch'],r['track'],r['finger'])for r in w['assignments']
                    if r['hand']!='R'or r['tick']<=a or r['end']>=b or r['tick']>=b)
    if locked(parent)!=locked(check):audit['boundary']+=1;return False
    audit['accepted']+=1
    return True

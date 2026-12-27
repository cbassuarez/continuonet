"""Keep the same random choice and fit the historical pulse contribution to a reachable gesture."""
from contextvars import ContextVar
from functools import wraps
from . import motif70 as memory,chance71

_plan=ContextVar('answer71',default=None)

def reserve(env,original):
    p=_plan.get()
    if original is not None or not p or len(p['clock'])!=len(env.score):return original
    return p['clock']

def anchor(event):
    p=_plan.get()
    return p['fixed'].get(event) if p else None

def bass(event,pitch,end):
    p=_plan.get()
    return p['lower'].get((event,pitch),end) if p else end

def entry(player,i,chosen):
    site=memory.problem(player,i)
    if not site:return chosen
    player.log[-1]['return70']=site
    proposed=_plan.get()
    if proposed and proposed['slot']==i and not proposed['goal']:return 1
    return chosen

def project(player,i,events):
    plan=_plan.get()
    if not plan or not plan['goal'] or plan['slot']!=i:return events
    line=player.log[-1]
    if line.get('action')!='base' or line.get('prior') or not line.get('return70'):return events
    from .finger71 import route
    return route(player,i,events) or events

def contacts(piece):
    join=piece['round024'].get('join29')
    if not join:
        return [(r['tick'],r['end'])for r in piece['fingering']['assignments']if r['track']==2]
    body=join['after']['body']
    origin=body['starts'][-1]
    return [(r['tick']-origin,r['end']-origin)for r in body['physical']['rows']
            if r['track']==2 and r['tick']>=origin]

def heard(keys,site):
    t=site['at']
    prior=memory._state.get()[1]
    notes=prior+tuple(keys)
    x=[]
    for a in (t-2880,t-1920,t-960,site['reference']):
        x.extend(memory.pulse(notes,a))
    return x,memory.pulse(keys,t)

def measured(p):
    # Hand corrections can move a contact. Only the completed plan determines
    # the cue for selection and the observation left in its ledger.
    keys=contacts(p)
    for i,line in enumerate(p['voicelines']):
        site=line.get('return70')
        if not site:continue
        x,activity=heard(keys,site)
        features=site['input'][:8]+x
        site.update(input=features,delta=memory.contrast(features),activity=activity)
        site.update(chance71.sample(p['seed'],p['structure'][i]['event'],activity[1],features,site['delta']))
    from r024.ledger24 import evidence
    p['round024']['evidence']=evidence(p)

def opportunity(p):
    from r042 import memory42
    from r044 import back44
    hold=memory42.protected(p)
    for a,b,*rest in back44.motions(p):
        hold.update((p['structure'][a]['event'],p['structure'][b]['event']))
    for i,line in enumerate(p['voicelines']):
        site=line.get('return70')
        if not site:continue
        event=p['structure'][i]['event']
        if (event in hold or line.get('prior')
                or line.get('flow54') or line.get('ending54')):continue
        motion=site['activity']
        goal=site['goal']
        if motion[1]==goal or site['input'][-3]!=goal:continue
        if goal and line.get('action')!='base':continue
        if not goal and line.get('entry14')=='plain':continue
        return dict(slot=i,event=event,site=site,before=motion,goal=goal)

def check(p,q,selected):
    from r029.join29 import require
    from r042 import memory42
    from r044 import back44
    import keyaudit,reader
    i=selected['slot'];j=selected['event'];v=selected['site']
    line=q['voicelines'][i]
    require(line.get('return70',{}).get('input')==v['input'],'different history')
    require((line.get('type')=='response71' if selected['goal']else line.get('entry14')=='plain'),'entry unavailable')
    x,motion=heard(contacts(q),v)
    require(x==v['input'][8:] and motion[1]==selected['goal'],'pulse unchanged')
    raw=keyaudit.decode(reader.verified24(p))
    trial=keyaudit.decode(reader.verified24(q))
    first,_=memory42.witness(p,raw,j)
    second,_=memory42.witness(q,trial,j)
    for k,a in first.items():require(second[k]==a,'changed '+k)
    for move in back44.motions(p):
        if back44.physical(p,move):require(back44.physical(q,move),'lost motion')
    for a,b in zip(p['voicelines'],q['voicelines'],strict=True):
        for key in ('flow54','ending54','prior','meet69'):
            if a.get(key):require(b.get(key)==a[key],'changed '+key)
    old,new=[x['round024'].get('performance54',{})for x in (p,q)]
    for label in ('roll','ending','link','status','wanted_roll','wanted_end'):
        require(old.get(label)==new.get(label),'changed '+label)
    return motion

def choose(read,args,kw):
    from r024.ledger24 import evidence
    from r042 import memory42
    p=read(*args,**kw)
    if not any('return70'in line for line in p['voicelines']):return p
    measured(p)
    selected=opportunity(p)
    if not selected:return p
    plan=memory42.plan(p,selected)
    plan['clock']=tuple(t['mpb']for t in p['trajectory'])
    brief=dict(selected,source=p['round024']['sha256'])
    token=_plan.set(plan)
    try:
        q=read(*args,**kw)
        measured(q)
        motion=check(p,q,selected)
    except (ValueError,AssertionError) as err:
        brief.update(status='declined',reason=str(err)[:120])
    else:
        p=q
        brief.update(status='played',after=motion)
    finally:
        _plan.reset(token)
    p['round024']['response71']=brief
    p['round024']['evidence']=evidence(p)
    return p

def listen(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,**kw):
            cont=kw.get('continuation')
            after=cont.get('after')if type(cont)is dict else None
            prior=memory._state.set(memory.prefix(after))
            plan=_plan.set(None)
            try:
                with lock:return choose(read,args,kw)
            finally:
                _plan.reset(plan)
                memory._state.reset(prior)
        return call
    return decorate

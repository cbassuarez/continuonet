"""Rehearse a written internal seventh at the same seed. Compare the finished performances."""
from contextvars import ContextVar
from functools import wraps
from r143 import interior143

_focus=ContextVar('inner144',default=None)

def selected(i):
    return i==_focus.get()

def release(p,i,m,stops):
    # A percentage of a long bar can lose an entire beat. Leave a small
    # finger transfer on either side without borrowing from the next grip.
    e=p.env
    j,root=getattr(e,'retained143',(None,None))
    if j is None or m==root or i not in (j-1,j)or not selected(j-1):return
    if m in e.leave[i] or m in e.carry[i]or m in e.enter[i]:return
    if i==j and m in e.path[i+1]:return
    d=p.b-p.a
    if p.kb.sec(d)<1.7:return
    # Preserve a real early lift and its order. Shorter native gaps are left alone.
    limit=p.kb.ticks(.125 if i==j-1 else .175)
    stops[m]=max(stops[m],d-limit)

def assess(p,i):
    import reader,keyaudit
    from r117 import renew117
    rows,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    def ms(t):return clock(t)/960000
    a,b=p['structure'][i:i+2]
    lo,x,y=[round(t*960)for t in (a['t'],b['t'],b['t']+b['d'])]
    data=[n for n in rows if n[0]<y and n[1]>lo and n[3]==2]
    life=renew117.levels()
    def space(start,end):
        last=ms(start);gaps=[]
        for t,u,k,h in data:
            if u<=start or t>=end:continue
            gaps.append(max(0.,ms(t)-last))
            last=max(last,min(ms(u),ms(t)+life[k]))
        gaps.append(max(0.,ms(end)-last))
        return sum(gaps),max(gaps)
    contacts=p['fingering']['assignments']
    def hand(n):
        return (n['tick'],n['end'],n['pitch'],n['track'],n['finger'])
    return dict(clock=tempo,prior=[hand(n)for n in contacts if n['tick']<lo],
                left=[n for n in rows if n[3]!=2],before=space(lo,x),after=space(x,y),
                entries=sum(t>=x for t,u,m,_ in data),keys=data)

def check(first,trial,i):
    from r029.join29 import require,complete,sevenths
    from r046 import lead46
    from r022.cadence import policy
    a,b=first['structure'][i:i+2]
    proof=trial['round024'].get('interior143',{})
    require(proof.get('selected')and proof['slot']==i,proof.get('reason','Seventh declined'))
    for key in ('seed','key','instrument','registration','bass','expanded','meter','time_signature'):
        require(first.get(key)==trial.get(key),'Changed '+key)
    def score(p):
        return [{k:v for k,v in s.items()if k!='voicing'} for s in p['structure']]
    require(score(first)==score(trial),'Changed score')
    lead46.check(first,trial)
    j=i+1
    for k,(r,s)in enumerate(zip(first['voicelines'],trial['voicelines'],strict=True)):
        for name in ('ending54','flow54','passage113','bass104'):
            require(bool(r.get(name))==bool(s.get(name)),'Lost '+name)
        if r['action']!='base':
            require(r['action']==s['action'],'Lost '+r['action'])
        if r.get('speaking'):
            require(s.get('speaking'),'Lost answering fingers')
    parent=assess(first,i);after=assess(trial,i)
    for key in ('clock','left','prior'):
        require(parent[key]==after[key],'Changed '+key)
    for key in ('before','after'):
        require(all(y<=x+200 for x,y in zip(parent[key],after[key])),'Longer gap '+key)
    require(after['entries']+1>=.75*parent['entries'],'Lost figuration')
    required=sevenths(trial,None)
    require(i in required,'Missing inner fifth')
    complete(trial,required,trial['fingering']['assignments'])
    heard=next(r for r in policy.inspect(trial,{b['event']:proof['degree']})if r['slot']==i)
    require(not heard['faults'],'Changed line')
    x=round(b['t']*960)
    other=(2*b['b']+7-b['degrees'][3])%12
    require(not any(k%12==other and u>x for t,u,k,h in after['keys']),'Conflicting third')
    return trial

def rehearse(read):
    @wraps(read)
    def call(*args,**kw):
        first=read(*args,**kw)
        if first['instrument']!='harpsichord'or not first['key'].endswith('m'):return first
        from r043 import rehearse43
        d=first['round024']
        if (not d['florid']or 'pulse33'in d or not rehearse43.ordinary(kw) or
            (kw.get('continuation')or{}).get('after')or (kw.get('continuation')or{}).get('keep')is not None
            or kw.get('ending')is not None):return first
        matches=list(interior143.target(first,d['allocation']['fixed']))
        if len(matches)!=1:return first
        i,row=matches[0]
        from r022.cadence import policy
        previous=next(t for t in policy.inspect(first,{row['event']:row['degree']})if t['slot']==i)
        if not previous['faults']:return first
        token=_focus.set(i)
        try:
            trial=read(*args,**kw)
            return check(first,trial,i)
        except (ValueError,AssertionError):
            return first
        finally:
            _focus.reset(token)
    return call

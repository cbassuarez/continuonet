"""Optional reply policy over the existing two routes to an extra moving part.

First reconstruct a valid anchor, a planned guide and the committed past.
Score the options the older keyboard knows how to play. No notes, durations
or tempos are edited here. A choice is still subject to full-hand rejection.
"""
import math
import answer27

MODES=('trace','plain','clock','selected','no_past','fixed')
SYNC=.078125  # 75 of 960 ticks, for category assignment only

def join(guide,when):
    return 1 if any(abs(t-when)<=SYNC for t,_ in guide[1:]) else 2

def evidence(player,i,events,quiet):
    row=player.log[-1];e=player.env;s=e.sl[i]
    if (quiet or i in player.omit or i+1==len(e.sl) or getattr(s,'hemi',0)
            or not .5<=s.d<=4 or getattr(s,'terminal',False)):
        return
    t,end=player.a,player.b
    strand=sorted((a,m) for a,u,m,h,k,r in events if h=='R' and k=='strand')
    if not strand:return
    held={n['m'] for n in player.held if n['a']<t<n['u']}
    home=player.lead21 or e.path[i][-1]
    if home in held:anchor=home
    else:
        if strand[0][0]-t>96:return
        anchor=strand[0][1]
    guide=[[0.,int(anchor)]]
    for a,m in strand:
        if m==guide[-1][1]:continue
        if not t<a<end or m<=s.b or abs(m-anchor)>10:return
        guide.append([round((a-t)/960.,7),int(m)])
    if len(guide)<2 or anchor<=s.b:return
    fixed=e.enter[i]|e.leave[i]|e.carry[i]
    starts={m for a,u,m,h,k,r in events if h=='R' and k in ('place','spread','resolution','division')
            and t<=a<=t+min(player.kb.ticks(.15),round(.24*(end-t)))}
    free=((starts|held)&set(player.support21 or e.path[i]))-fixed-{home,anchor}
    free={m for m in free if m>s.b and abs(m-anchor)<=12}
    # The two inherited gates operate on an entire pool. Avoid pushing a
    # gesture in an unscored or prescribed voice through a different gate.
    if not free or (set(player.support21 or e.path[i])-{home})!=free:return
    # Note ends are censored. Only a key genuinely sustained into this
    # proposal can set its current tie bit. The future is never consulted.
    past=sorted(([int(n['m']),round((n['a']-t)/960.,7),round((min(t,n['u'])-t)/960.,7)]
                 for n in player.kb.notes[:player.initial] if n['hand']=='R'
                 and t-1920<=n['a']<t and n['m']>s.b-9),key=lambda r:(r[1],r[2],r[0]))
    mode=player.response27
    mask=mode=='no_past' or i in player.mask27
    fit=answer27.parameters()
    offers=[]
    for m in sorted(free):
        x=dict(guide=guide,length=round((end-t)/960.,7),support=int(m),bass=int(s.b),
               past=[] if mask else past,held=[home in held,m in held])
        f=fit[mode if mode in ('clock','plain')else 'selected']
        p=list(FIXED) if mode=='fixed' else answer27.predict(x,f).tolist()
        offers.append(dict(x=x,p=p))
    row['answer27']=dict(offers=offers,masked=mask,mode=mode,home=int(home))

def signal(player):
    if not player.response27:return None
    return player.log[-1].get('answer27')

# Pilot on six retired open readings, 144 questions. A small shrinkage
# away from the rarest group. This measures proposal bias, never taste.
PRIOR=(.74,.10,.16)
FIXED=(.75,.20,.05)

def change(c,guide,t,end):
    for a,m in zip(c['attack'],c['keys']):
        if t<a<end and m!=c['m']:return join(guide,(a-t)/960.)
    return 0

def ratio(p,y):
    return math.log((p[y]+.003)/(p[0]+.003))-math.log(PRIOR[y]/PRIOR[0])

def mix(values):
    return math.log(sum(math.exp(u) for u in values)/len(values))

def limit(z):
    return .70*max(-1.8,min(1.8,z))

def gate(player,base,cands):
    item=signal(player)
    if not item:return base
    if cands is not None and {c['m'] for c in cands}-{o['x']['support'] for o in item['offers']}:return base
    # Compute a correction once per finger. A prolific family may have
    # dozens of shapes with an identical first note. Count each class
    # just once. An unavailable movement cannot open the gate.
    offsets=[];ability=[]
    for offer in item['offers']:
        x=offer['x'];p=offer['p'];m=x['support']
        if cands is None:classes=[1,2]
        else:
            classes=sorted({change(c,x['guide'],player.a,player.b)
                             for c in cands if c['m']==m}-{0})
        if not classes:continue
        ability.append((m,classes))
        z=math.log((sum(p[k] for k in classes)+.003)/(p[0]+.003))
        offsets.append(z-math.log(sum(PRIOR[k] for k in classes)/PRIOR[0]))
    if not offsets:return base
    delta=limit(mix(offsets))
    item['division' if cands is not None else 'ornament']=dict(available=ability,delta=delta)
    if player.response27=='trace':return base
    z=list(base);z[1]+=delta
    return z

def rank(player,z,cands):
    item=signal(player)
    if not item:return z
    index={v['x']['support']:v for v in item['offers']}
    if 'division' not in item:return z
    inc=[];ys=[]
    for c in cands:
        opt=index.get(c['m'])
        y=change(c,opt['x']['guide'],player.a,player.b) if opt else 0
        ys.append(y)
        inc.append(limit(ratio(opt['p'],y)) if y else 0.)
    item['options']=[ys.count(k) for k in (0,1,2)]
    if player.response27!='trace':
        for j,u in enumerate(inc):z[j]+=u
    return z

"""Play one figure at a time. The next position is an option, never an observation."""
from collections import defaultdict
from copy import copy,deepcopy
from itertools import combinations
from dataclasses import asdict
import math
import numpy as np
import decisions as dc, pitch, sixth19, voices, cadence9, sequences
import continuation as co, texture as tx
import support23, parts24
import voice20, voice15, poly10, substitution15

def empty():
    return defaultdict(set),defaultdict(set),defaultdict(set),{}

def norm(w):
    total=w.sum()
    return w/total if total else w

def steps(a,b,u,v):
    """Which fingers owe an actual resolution or a clausula?"""
    result=[]
    for p,q in voices.targets(a,b):
        for r,(m,n)in enumerate(zip(u,v)):
            if m%12==p and n%12==q and m-n in (1,2):
                result.append(('resolve',r,m,n));break
    if hasattr(a,'approach'):result.extend(cadence9.motions(a,b,u,v))
    return tuple(result)

def tied(a,b,u,v,prepared=()):
    # Anticipate the possibility of a prepared fourth, ninth or seventh.
    # The dissonant member is visible now. Its later voicing is still open.
    return {x for x,y in zip(u,v)if x==y and x%12 in a.pcs
            and (x%12 in prepared or any(x%12==b.degrees.get(n) for n in (4,7,9)))}

def outgoing(a,b,u,v,prepared=()):
    moves=steps(a,b,u,v)
    carry=tied(a,b,u,v,prepared)
    leave=carry|{x for k,r,x,y in moves}
    enter={y for k,r,x,y in moves}
    return moves,carry,leave,enter

def pair_chains(a,b):
    return sixth19.eligible(a) and sixth19.eligible(b) and abs(a.b-b.b) in (1,2)

class Board:
    """Vocabulary and pairwise relations. No path or backward message for a piece."""
    def __init__(self,sl,home,extra):
        self.sl=sl
        self.positions=[dc.vocabulary(s,home,extra,i) for i,s in enumerate(sl)]
        self.reduced={}
        self.pairs23={}
        self.octaves=extra
        self.excluded={}
        # A written 9-8, for example, is a single compound figure. Check
        # whether a tied ninth at this height can reach an eighth on the
        # same bass. No choice of the later hand enters the probability.
        self.prepared=[set() for _ in sl]
        self.falls={}
        for j,(b,c) in enumerate(zip(sl,sl[1:])):
            if b.event==c.event and (b.b-c.b)%12==0 and voices.targets(b,c):
                self.prepared[j].update(x for x,y in voices.targets(b,c))
                self.falls[j]={v:self.releases(j,v) for v in self.positions[j]}
            if j and b.role=='64' and (b.b-sl[j-1].b)%12==0:
                self.prepared[j].update(b.degrees[n] for n in (4,6)if n in b.degrees)
        self.links={};self.spans=sequences.recognize(sl)
        self.pattern={j:q for q in self.spans for j in range(q.start,q.stop)}
        first=sl[0];vs=self.positions[0];model=pitch.load()
        prior=np.array([math.exp(-model.treble(first.role,first.b,v[-1])) for v in vs])
        prior*=np.mean([[math.exp(-w) for w in model.costs(first,first,u,vs).values()] for u in vs],axis=0)
        self.opening=norm(prior)

    def releases(self,j,v):
        b,c=self.sl[j:j+2]
        waiting=set()
        for w in self.positions[j+1]:
            if dc.constraint(b,c,v,w,None)>=80:continue
            moves,carry,leave,enter=outgoing(b,c,v,w)
            if leave&enter:continue
            waiting.add(tuple((r,m) for role,r,m,n in moves if role=='resolve'))
        return waiting

    def retains(self,i,u,v):
        return (u,v) in self.pairs23.get(i+1,())

    def depart(self,i,u,v,prev):
        a,b=self.sl[i:i+2]
        moves,carry,leave,enter=outgoing(a,b,u,v,self.prepared[i+1])
        if self.retains(i,u,v):
            fourth,fifth=support23.dyad(v,b)
            carry.add(fourth);leave.add(fourth)
        if prev and self.retains(i-1,prev,u):
            fourth,fifth=support23.dyad(u,a)
            carry.add(fifth);leave.add(fifth)
        return moves,carry,leave,enter

    def reachable(self,i,u,v):
        if self.retains(i,u,v):return True
        if i+1 in self.pairs23 and len(set(v))==2:return False
        need=self.prepared[i+1]
        if not need:return True
        common=set(self.sl[i].pcs)&need
        if not common.issubset({m%12 for m,n in zip(u,v) if m==n}):return False
        if i+1 not in self.falls:return True
        return any(all(m%12 not in common or voices.prepared_key(u,v,r,m) for r,m in wait)
                   for wait in self.falls[i+1][v])

    def _reset_reductions(self):
        # A fresh replay after an unrelated fingering edit must encounter
        # the original menu, even if the last attempt needed fewer keys.
        for j,old in self.reduced.items():
            self.positions[j],self.falls[j]=old
            self.links.pop(j-1,None)
            self.links.pop(j,None)
        self.reduced.clear()
        self.pairs23.clear()

    def _two_key_fourth(self,i):
        """Only after all ordinary arrivals fail, let the lower part rest.

        Require the next written figure to include its own 4-3. Every
        pitch the figure demands must fit the fourth and fifth. This
        does not consult a later figure or a proposed future performance.
        """
        j=i+1
        if j in self.reduced or j not in self.falls:return False
        a,b=self.sl[i:j+1]
        fourth=b.degrees.get(4)
        fifth=b.degrees.get(5)
        if (b.role!='4' or fourth not in self.prepared[j] or fourth not in a.pcs
                or fifth is None or not required(b)<={fourth,fifth}):return False
        floor=max(49,b.b+1+12*(b.event in self.octaves))
        shapes=[]
        for x in range(floor,85):
            if x%12!=fourth:continue
            y=x+(fifth-fourth)%12
            if not x<y<=min(84,x+3):continue
            # As for a sixth, equal guide entries mean ONE physical key.
            # The third slot is the fifth. No extra bass doubling.
            v=(x,x,y)
            waits=self.releases(j,v)
            if any(any(m==x for _,m in w)for w in waits):shapes.append((v,waits))
        if not shapes:return False
        self.reduced[j]=self.positions[j],self.falls[j]
        self.positions[j]=tuple(self.positions[j])+tuple(v for v,_ in shapes)
        self.falls[j]={**self.falls[j],**dict(shapes)}
        self.links.pop(i,None)
        self.links.pop(j,None)
        return True

    def edge(self,i):
        if i in self.links:return self.links[i]
        a,b=self.sl[i:i+2];us,vs=self.positions[i:i+2]
        chain=pair_chains(a,b)
        kernel=sixth19.costs if chain else pitch.load().costs
        e=np.zeros((len(us),len(vs)))
        dest=copy(b)
        # Sensitivity derived from a third figure belongs to b's own turn.
        if hasattr(dest,'sensitive19'):dest.sensitive19=set()
        for j,u in enumerate(us):
            costs=kernel(a,b,u,vs)
            for k,v in enumerate(vs):
                if not self.reachable(i,u,v):continue
                cost=dc.constraint(a,b,u,v,None)
                if cost>=80:continue
                if chain:cost+=sixth19.transition(a,dest,u,v)
                # Preserve a possible preparation without asking for the
                # spelling or hand of the figure after the destination.
                for n in (4,9):
                    p=b.degrees.get(n)
                    if (p is not None and p in a.pcs and not any(x==y and x%12==p for x,y in zip(u,v))
                            and not (n==4 and self.retains(i,u,v))):
                        cost+=10.
                e[j,k]=math.exp(-cost-costs[v])
        self.links[i]=e
        return e

    def available(self,i):
        blocked=self.excluded.get(i,())
        return np.asarray([float(u not in blocked) for u in self.positions[i]])

    def toward(self,i,extend):
        """Marginalize landings. Only an exact sequence can extend the horizon."""
        if i+1==len(self.sl):return None,i
        span=self.pattern.get(i) if extend else None
        entrance=self.pattern.get(i+1) if extend else None
        preparing=bool(entrance and entrance.start==i+1 and entrance.kind=='transposition')
        if preparing:span=entrance
        end=max(i+1,span.stop-1)if span and span.kind=='transposition' else i+1
        message=self.available(end)
        for j in reversed(range(i+1,end)):
            new=(self.edge(j)@message)*self.available(j)
            if not np.any(new):return self.toward(i,False)
            message=norm(new)
        if preparing:
            # At the entrance rule out dead ends, but do not bias the
            # preceding figure toward frequent positions in the pattern.
            message=(message>0).astype(float)
        if not pair_chains(self.sl[i],self.sl[i+1]) and (preparing or end==i+1):
            # A single 6 will not anticipate an unseen chain after it.
            for j,v in enumerate(self.positions[i+1]):
                if len(set(v))<3 and i+1 not in self.reduced:message[j]=0
        return self.edge(i)*message[None,:],end

    def options(self,p,i):
        if not i and self.reduced:self._reset_reductions()
        e=p.env;s=e.sl[i];us=self.positions[i]
        if i:
            prev=e.path[i-1]
            prev_index=self.positions[i-1].index(prev)
            mass=self.edge(i-1)[prev_index].copy()
        else:mass=self.opening.copy()
        mass*=self.available(i)
        right,end=self.toward(i,p.patterns21)
        required=e.enter[i]|e.carry[i]
        if p.due:required=required|{p.due[1]}
        for j,u in enumerate(us):
            if mass[j]==0:continue
            if not required.issubset(u):
                mass[j]=0;continue
            if p.due:
                moved=u[p.due[0]]!=p.due[1]
                if moved!=bool(p.log[-1].get('moving_arrival')):
                    mass[j]=0;continue
            if i:
                prevslot=e.sl[i-1]
                if steps(prevslot,s,prev,u)!=p.promised21:
                    mass[j]=0;continue
                if any(not p.kb.down(m,p.a) for m in e.carry[i]):
                    mass[j]=0;continue
                if any(p.kb.down(m,p.a)for m in e.enter[i]):
                    mass[j]=0;continue
            if getattr(s,'sixth19',None):
                degree=sixth19.doubled(s.b,u)
                if (s.b%12,s.degrees[3],s.degrees[6])[degree] in s.sensitive19:
                    mass[j]*=math.exp(-6)
            if right is None:continue
            t=e.sl[i+1]
            for k,v in enumerate(self.positions[i+1]):
                if not right[j,k]:continue
                retained=i and self.retains(i-1,prev,u)
                if retained and not support23.release(s,t,u,v):
                    right[j,k]=0;continue
                moves,carry,leave,enter=self.depart(i,u,v,prev if i else None)
                # A common dissonance must already have been prepared before
                # resolving on a stationary bass. No retrospective attacks.
                if i and (s.b-t.b)%12==0 and any(
                        role=='resolve' and x%12 in prevslot.pcs and
                        (not p.kb.down(x,p.a) or not (voices.prepared_key(prev,u,r,x) or
                            (retained and u[r]==x and x in e.carry[i])))for role,r,x,y in moves):
                    right[j,k]=0;continue
                if leave&enter:right[j,k]=0;continue
            mass[j]*=right[j].sum()
        if not mass.any() and p.due and self._two_key_fourth(i):
            return self.options(p,i)
        if not mass.any() and p.chain23 and support23.permit(self,p,i,required23):
            return self.options(p,i)
        return norm(mass),right,end

def contact_summary(player,i):
    kb=player.kb;s=player.env.sl[i];a,b=player.a,player.b
    notes=sorted({(n['m'],n['a'],min(n['u'],b))for n in player.held+kb.notes[player.initial:]
                  if n['hand']=='R' and n['u']>a and n['a']<b},key=lambda z:(z[1],z[0]))
    d=kb.sec(b-a)
    beats=[(m,kb.sec(x-a),kb.sec(y-a))for m,x,y in notes]
    args=(s.b,s.role,s.d,d,beats)
    return notes,co.Cell(*args),co.Cell(*args,fresh_only=True),beats

def sample(rng,probs):
    return int(rng.choice(len(probs),p=norm(np.asarray(probs,dtype=float))))

def scheme(i,p):
    e=p.env;bo=e.board;span=bo.pattern.get(i) if p.patterns21 else None
    mass,right,end=bo.options(p,i)
    if not mass.any() and p.mobile24:
        rescue=parts24.mobile(p,i)
        if rescue is not None:mass,right,end=rescue
    if not mass.any():
        raise NoReading(i,'no compatible arrival',e.path[max(i-1,0)],p.due,p.promised21)
    positions=bo.positions[i]
    force=p.force21.get(i,{})
    current=force.get('grip')
    if current is not None:
        ix=positions.index(tuple(current))
        if mass[ix]<=0:raise NoReading(i,'forced grip unreachable',current)
        mass[:]=0;mass[ix]=1.
    # Identical opportunities receive common draws, even under intervention.
    # In a repeated written cell couple the draw by phase, still conditional
    # on the last accepted position, obligations and changing legal set.
    clock=span.start+span.phase(i) if span else i
    rng=np.random.default_rng([p.seed,21001,clock])
    noise=rng.gumbel(size=len(mass))
    merit=np.log(mass.clip(1.e-200))+noise
    order=[int(j)for j in np.argsort(-merit)if mass[j]>0]
    eligible=[positions[j] for j in order]
    if end>i+1 and bo.pattern[i+1].start==i+1:
        span=bo.pattern[i+1]
    for index,j in enumerate(order):
        u=positions[j]
        v=None
        if right is not None:
            ws=right[j]
            k=sample(np.random.default_rng([p.seed,clock,21002,*u]),ws)
            v=bo.positions[i+1][k]
        yield u,v,float(merit[j]),dict(span=asdict(span)if span else None,
            through=end,reachable=eligible,probabilities=[float(mass[j])for j in order])

class NoReading(ValueError):
    pass

def parallel_landing(notes,cut,bass,next_bass,pitch,dest):
    """Test only a linked last attack against the actual written bass.

    A release before the ornamental note began is not a sounding pair.
    The next bass and the exact landing key are known at commitment.
    """
    if (next_bass-bass)*(dest-pitch)<=0:return False
    if (pitch-bass)%12 not in (0,7) or (dest-next_bass)%12!=(pitch-bass)%12:return False
    key=next((n for n in reversed(notes) if n['hand']=='R' and n['m']==pitch
              and 0<=cut-n['u']<=55),None)
    return bool(key and any(n['bass'] and n['m']==bass and
        max(key['a'],n['a'])<min(key['u'],n['u']) for n in reversed(notes)))

def required(s):
    r=set(s.must)
    if getattr(s,'open_fifth',False):return {s.b%12,(s.b+7)%12}
    for n in (3,4,6,7,9):
        if n in s.degrees:r.add(s.degrees[n])
    return r

required23=required

def masks(p,i,u):
    """Filter support *before* playing. A guide describes possible harmony.
    Keys not retained by this choice will not sound simply because they fit.
    """
    e=p.env;s=e.sl[i];need=required(s)
    fixed=e.enter[i]|e.carry[i]|e.leave[i]
    keys=tuple(sorted(set(u)))
    masks=defaultdict(list)
    for n in range(1,len(keys)+1):
        for notes in combinations(keys,n):
            if not fixed.issubset(notes)or not need<={m%12 for m in notes}:continue
            if len(notes)==1 and (s.role!='_' or getattr(s,'approach',False) or
                    getattr(s,'arrival',False)or i in (0,len(e.sl)-1)):continue
            if (getattr(s,'terminal',False) or getattr(s,'open_fifth',False))and n<len(keys):continue
            masks[n].append(notes)
    if len(keys)==3 and not getattr(s,'open_fifth',False) and s.role in ('_','53','6'):
        for m in range(max(s.b+1+12*(s.event in e.extra),49,keys[-1]-12),min(85,keys[0]+13)):
            if m in keys or m%12 not in s.pcs or m%12==getattr(s,'leading',-1):continue
            if (i+1<len(e.sl) and m in (e.sl[i+1].b,e.sl[i+1].b+12))or p.kb.down(m,p.a):continue
            if m<keys[0] or m>keys[-1]:
                # The extra key is support, not a free move of a cadence voice.
                if hasattr(s,'approach') or getattr(s,'arrival',False):continue
            if any(m%12==s.degrees.get(n) for n in (4,7,9)):continue
            masks[4].append(tuple(sorted((*keys,m))))
    return masks

def links(before,now,held,paths):
    """Pair contacts by minimum motion from their sounding tails. A tied key
    has priority. The pairing is independent of which intervals it produces.
    """
    from itertools import permutations
    count=min(len(before),len(now))
    def distance(pair):
        a,b=pair
        tail=paths[a][-1] if paths else a
        return (abs(tail-b)+.3*abs(a-b)-25*(tail==b and b in held)-int(a==b))
    options=(tuple(zip(keys,vals))for keys in combinations(sorted(before),count)
             for vals in permutations(now,count))
    return min(options,key=lambda pairs:sum(map(distance,pairs)))

def parallels(bass,before,other,now,held=(),paths=None):
    """Recheck the actual texture, including an optional fourth part."""
    motion=((bass,other),)+links(before,now,held,paths)
    return any((y-x)*(v-u)>0 and (u-x)%12==(v-y)%12 and (u-x)%12 in (0,7)
               for (x,y),(u,v) in combinations(motion,2))

def narrow(p,i,u,v,menu):
    e=p.env;s=e.sl[i];old=p.frame21
    allowed=defaultdict(list);clear=defaultdict(list)
    held={m for m in old.live if p.kb.down(m,p.a)}if old else set()
    for n,options in menu.items():
        for keys in options:
            if old and parallels(old.bass,old.support,s.b,keys,held,old.paths):continue
            allowed[n].append(keys)
            # Preserve a way into the provisional position. This is a
            # preference, since the next figure may change its support.
            if v and parallels(s.b,keys,e.sl[i+1].b,tuple(sorted(set(v))),e.carry[i+1]):continue
            clear[n].append(keys)
    return clear or allowed

def select_texture(p,i,u,v,variant):
    e=p.env;s=e.sl[i];a=tx.Written.slot(s)
    t=tx.Written.slot(e.sl[i+1]) if v is not None else None
    old=p.frame21
    # The texture model only saw unambiguous cues during pretraining.
    observed=copy(old).chosen(old.cues[0] if len(old.cues)==1 else None) if old else None
    menu=narrow(p,i,u,v,masks(p,i,u))
    if not menu:raise NoReading(i,'support mask',u)
    cp=tx.probabilities('count',observed,a,t,mode=p.texture21)
    sizes=sorted(menu)
    rng=np.random.default_rng([p.seed,i,21101,variant])
    probs=norm(cp[[n-1 for n in sizes]])
    size=sizes[sample(rng,probs)]
    forced=p.force21.get(i,{})
    if 'count'in forced:
        size=forced['count']
        if size not in menu:raise NoReading(i,'unavailable count',size)
    choice=menu[size]
    keys=choice[sample(rng,[1+len(set(notes)&set(old.live)) if old else 1 for notes in choice])]
    if 'keys'in forced:
        keys=tuple(forced['keys'])
        if keys not in menu.get(len(keys),()):raise NoReading(i,'unavailable support',keys)
    ps=tx.probabilities('lead',observed,a,t,keys,mode=p.texture21)
    leader=ps.copy()
    if p.period21 and old and old.line():
        from period_lines import logp
        melody=np.asarray([logp(list(old.line()),[m],bass=s.b,next_bass=t.b if t else None,
                    role=a.role) for m in keys])
        if np.isfinite(melody).all():
            leader=norm(ps*np.exp(.55*(melody-melody.max()).clip(-4,0)))
    m=keys[sample(rng,leader)]
    # A pickup which committed a landing continues into that key. The
    # remaining fingers are free to answer above or below it.
    if p.log[-1]['prior'] and p.log[-1]['prior'][1] in keys:
        arrival=p.log[-1]['prior'][1]
        prior=p.log[-2].get('reader',{}).get('texture',{})
        if prior and p.log[-2].get('rank') is not None:
            rank=p.log[-2]['rank']
            if p.log[-2]['grip'][rank]==prior['heard_lead']:
                m=arrival;leader=np.array([float(x==m)for x in keys])
    if 'lead'in forced:
        m=forced['lead']
        if m not in keys:raise NoReading(i,'lead absent',m)
    cue=float(tx.probabilities('cue',observed,a,t,keys,mode=p.texture21)[1]) if len(keys)>1 else 0.
    return keys,m,dict(sizes=sizes,count=probs.tolist(),positions=keys,lead=m,
                      lead_prob=leader.tolist(),keyboard=ps.tolist(),move=cue)

class Player(voice20.Player):
    reading21=True
    def __init__(self,*args,continuation='selected',patterns=True,texture='off',period=False,
                 force21=None,proof21=False,guard_approaches=False,chain23=None,return24=None,intervene24=None,mobile24=False,bar26=None,
                 response27=None,mask27=(),carry28=None,mask28=None,**kw):
        super().__init__(*args,**kw)
        if continuation not in ('selected','off',*co.DIMS):raise ValueError('Unknown continuation')
        if texture not in ('off','selected','written','played'):raise ValueError('Unknown texture')
        if period and texture=='off':raise ValueError('A period line needs an active voice')
        if chain23 not in (None,'flex','page','recent','chain','selected'):raise ValueError('Unknown support policy')
        if chain23 and (texture!='off' or period or continuation!='selected' or not patterns):
            raise ValueError('Support chains require the local configuration')
        self.chain23=chain23
        self.history23=()
        if return24 and (chain23!='selected' or return24 not in parts24.MODES):
            raise ValueError('Use the reference chain player for the optional re-entry policy')
        if intervene24 and not return24:
            raise ValueError('A history intervention needs the re-entry player')
        if bar26 is not None:
            import passage26
            if not chain23 or return24 or bar26 not in passage26.MODES:
                raise ValueError('Use the chain player alone with a supported bar model')
            if self.env.cycles>1:
                if self.env.meter not in (3,4):raise ValueError('Measured returns support three or four quarters')
                self.env.bar26=bar26
        self.response27=None
        self.mask27=frozenset(mask27)
        if response27 is not None:
            import joint27
            if response27 not in joint27.MODES or chain23!='selected' or bar26!='open':
                raise ValueError('Use reader.answers with a supported response model')
            if self.env.cycles>1:self.response27=response27
        if self.mask27 and response27!='selected':raise ValueError('Mask needs the selected model')
        self.carry28=carry28
        if carry28 is not None:
            import carry28 as contacts
            if (carry28 not in contacts.MODES or chain23!='selected' or return24 or bar26 or response27):
                raise ValueError('Use reader.sustain with the chain player alone')
            self.history28=()
            self.ticket28=None
            self.mask28=dict(mask28 or {})
        if mask28 and carry28!='memory':
            raise ValueError('Use the memory policy for removing one older observation')
        self.mobile24=mobile24
        if mobile24 and not chain23:raise ValueError("Rank recovery requires reader.chains")
        self.return24=return24
        self.intervene24=intervene24
        self.heard24=()
        self.model21=continuation;self.texture21=texture;self.period21=period
        self.patterns21=patterns;self.force21={int(k):v for k,v in (force21 or {}).items()}
        self.proof21=proof21;self.promised21=()
        self.past21=None;self.frame21=None;self.support21=None;self.lead21=None
        self.ids21={};self.identity21=0
        self.env.tag['reader']=dict(continuation=continuation,texture=texture,period=period,
                               sequences=[asdict(q)for q in self.env.board.spans] if patterns else [])
        if chain23:self.env.tag['reader']['chains']=chain23
        if getattr(self.env,'bar26',None):self.env.tag['reader']['bar26']=self.env.bar26
        if self.response27:self.env.tag['reader']['response27']=self.response27
        if self.carry28:self.env.tag['reader']['carry28']=self.carry28
        if mobile24:self.env.tag['reader']['mobile24']=True
        if return24:self.env.tag['reader']['reentry']=return24
        if intervene24:self.env.tag['reader']['intervention24']=intervene24
        self.guard_approaches=guard_approaches
        if guard_approaches:self.env.tag['reader']['guard_approaches']=True
    def prepare(self,i,protect):
        self.protect21=protect

    def shadow(self):
        # Only the mutable playing state belongs to a trial. In particular
        # the original key-down records must survive rejected extensions.
        e=self.env;copyenv=copy(e);copyenv.path=e.path.copy()
        for field in ('enter','leave','carry'):
            old=getattr(e,field)
            setattr(copyenv,field,defaultdict(set,{j:set(v)for j,v in old.items()}))
        # Placement consumes a timing RNG and advances a pulse filter.
        # Only the winning replay is allowed to advance either of them.
        mem=copy(self.kb.memory);mem.env=copyenv
        mem.previous=deepcopy(mem.previous)
        mem.timing_rng=deepcopy(mem.timing_rng)
        if mem.micro9:
            mem.micro9=copy(mem.micro9);mem.micro9.pending=list(mem.micro9.pending)
        memo={id(e):copyenv,id(self.kb.memory):mem}
        if self.chain23:memo[id(self.history23)]=self.history23
        if self.return24:memo[id(self.heard24)]=self.heard24
        slots=self.log[:-2]
        for x in slots:memo[id(x)]=x
        for x in self.kb.notes:
            if x['u']<self.a and x is not self.kb.keys.get(x['m']):memo[id(x)]=x
        for a in (self.store,self.remember13,self.periods):
            for x in a:
                if isinstance(x,dict):memo[id(x)]=x
        return deepcopy(self,memo)

    def enact(self,i,u,v,variant,args):
        e=self.env;kb=self.kb;s=e.sl[i]
        e.path[i]=u
        self.parallel21=False
        moving=self.log[-1].get('moving_arrival')
        if moving:
            key=self.due[1]
            self.due=(u.index(key),key)
            self.log[-1]['prior']=self.due
        self.promised21=()
        if v is not None:
            e.path[i+1]=v
            moves,carry,leave,enter=e.board.depart(i,u,v,e.path[i-1] if i else None)
            self.promised21=moves
            e.carry[i+1]=carry;e.leave[i]=leave;e.enter[i+1]=enter
        # The old response and cadence models now see the provisional
        # destination. Neither may choose a grip beyond it.
        super().prepare(i,self.protect21)
        if self.due:
            raise NoReading(i,'unconsumed prior',self.due)
        self.support21=None;self.lead21=None
        detail={}
        if self.texture21!='off':
            self.support21,self.lead21,detail=select_texture(self,i,u,v,variant)
        if self.chain23:
            self.support21,self.lead21,support_plan=support23.candidate(self,i,u,v,required,parallels)
        self.variant21=variant;self.detail21=detail
        old={}
        if variant:
            for name in ('random14','draw15','draw12','draw13','choice'):
                old[name]=getattr(self,name)
                setattr(self,name,int(old[name])+200003*variant)
            self.rng=np.random.default_rng([self.seed,i,1343,variant])
        project,donor,mode,seed,rare,line,probe=args
        super().segment(i,project,donor,mode,seed,rare,line,probe)
        if self.carry28:
            import carry28
            carry28.commit(self,i)
        for name,value in old.items():setattr(self,name,value)
        notes,full,fresh,relative=contact_summary(self,i)
        if self.chain23:
            support23.commit(self,i,kb.sec(self.b-self.a),relative,support_plan)
        if self.return24:parts24.commit(self,i,notes)
        if self.support21 and self.texture21!='off':
            actual=tx.listen(tx.Written.slot(s),kb.sec(self.b-self.a),relative,self.support21)
            if not required(s)<={m%12 for m,x,y in notes}:
                raise NoReading(i,'required pitch absent')
            if not actual.support:raise NoReading(i,'no parts')
            heardlead=(self.lead21 if self.lead21 in actual.support else actual.lead if actual.lead is not None
                       else min(actual.support,key=lambda m:abs(m-self.lead21)))
            # Recover any performed contour including a skip, from verified
            # strikes only. Do not append a possible next landing.
            row=self.log[-1]
            principal=actual.lead or self.lead21
            if row.get('keys') and 'rank'in row:
                principal=u[row['rank']]
                keys=tuple(m for m,x in zip(row['keys'],row['onsets'])if x<self.b and
                    any(m==p and a<=x<y for p,a,y in notes))
                if keys and principal in actual.support:
                    actual.paths[principal]=keys
                    if principal!=heardlead:detail['answer']=dict(home=principal,keys=keys)
            if self.lead21 in actual.support and any(n['kind']=='strand' for n in kb.notes[self.initial:]):
                line=[m for m,x,y in notes if m==self.lead21 or
                      any(q['m']==m and q['a']==x and q['kind']in ('strand','period')
                          for q in kb.notes[self.initial:])]
                if len(line)>1:
                    actual.paths[self.lead21]=tuple(line)
                    heardlead=self.lead21
            if self.period21:
                from period_lines import logp
                line=actual.paths.get(heardlead,())
                old=self.frame21.line() if self.frame21 else ()
                detail['historical']=dict(previous=old,
                    score=logp(list(old),list(line),bass=s.b,role=s.role),
                    one_step=logp(list(old[-1:]),list(line),bass=s.b,role=s.role),
                    offer=row.get('period_offer'))
                if row.get('period'):detail['period']=row['period']
            self.assign(actual,heardlead,detail)
            if moving and self.ids21.get(moving['pitch'])!=moving['voice']:
                raise NoReading(i,'arrival would change parts')
            self.frame21=actual.chosen(heardlead)
            detail.update(heard_lead=heardlead,heard=actual.support,line=actual.line(),
                          held=actual.held,cues=actual.cues)
        if v is not None:e.path[i+1]=None
        self.past21=full
        return notes,fresh,detail

    def _other_rank(self,i):
        """Respect the bound *part* when a new support enters below it.

        Coordinate changes are available only after a failed support
        search. Require the old line's exact key, attack and voice ID.
        """
        if (not i or not self.due or not self.frame21 or self.promised21
                or self.env.carry[i] or self.env.enter[i] or self.force21.get(i)
                or self.log[-1].get('moving_arrival')):return False
        prior=self.log[-2]
        if prior['action']!='bind' or prior.get('rank') is None:return False
        r,key=self.due
        origin=prior['grip'][prior['rank']]
        if origin not in self.ids21 or prior['keys'][-1]!=key:return False
        if not self.frame21.paths.get(origin) or self.frame21.paths[origin][-1]!=prior['keys'][-2]:
            return False
        self.log[-1]['moving_arrival']=dict(pitch=key,previous_rank=r,
                    origin=origin,voice=self.ids21[origin])
        return True

    def segment(self,i,*args):
        e=self.env
        nextfig=co.Written.slot(e.sl[i+1])if i+1<len(e.sl)else None
        prefix=co.Prefix(self.past21,nextfig)
        pool=[];failures=[];entered=0;parts=[];blocked_support=False
        forced=self.force21.get(i,{})
        for u,v,prior,opportunity in scheme(i,self):
            variations=(0,1)if i and i+1<len(e.sl) else (0,)
            if 'variant'in forced:variations=(int(forced['variant']),)
            independent=np.random.default_rng([self.seed,i,21111,*u])
            tie=independent.gumbel(size=len(variations));tie-=tie.max()
            accepted=False
            for j,variant in enumerate(variations):
                branch=self.shadow()
                branch.replay=None
                try:
                    notes,c,detail=branch.enact(i,u,v,variant,args)
                except (voice15.Blocked,NoReading) as exc:
                    if isinstance(exc,NoReading) and exc.args[1:2]==('support mask',):
                        blocked_support=True
                    failures.append(str(exc));continue
                score=co.score(prefix,c,self.model21)
                item=dict(grip=u,toward=v,variant=variant,prior=prior+float(tie[j]),
                          learned=score,contacts=notes,texture=detail,arrival=branch.join21)
                if branch.parallel21:item['parallel_landing']=True
                parts.append(voice15.parts(branch.kb.notes))
                pool.append(item);accepted=True
            entered+=int(accepted)
            if entered>=3:break
        if not pool and blocked_support and self._other_rank(i):
            return self.segment(i,*args)
        if not pool:raise NoReading(i,'no playable candidate',failures[:3])
        center=float(np.median([q['learned'] for q in pool]))
        for q in pool:
            q['delta']=.85*max(-1.15,min(1.15,q['learned']-center))
            historic=q['texture'].get('historical')
            # Correct the motion score only by what the previous gesture
            # adds beyond its last pitch. Do not pay twice for proximity.
            bonus=0. if not historic else historic['score']-historic['one_step']
            q['contour']=.5*max(-1.25,min(1.25,bonus))
            q['weight']=q['prior']+q['delta']+q['contour']
        # Do not pass an impossible gesture on to the next figure. Test in
        # score order, using just the already played prefix and this trial.
        eligible=[v for v in pool if not v.get('parallel_landing')]
        if not eligible:
            if i in self.deny15:raise NoReading(i,'no independent landing')
            self.deny15.add(i)
            self.omit.add(i)
            self.log[-1].update(simplified=True,plain_approach=True,parallel_choices_declined=len(pool))
            return self.segment(i,*args)
        # Preserve the released normalization and search budget. A
        # prohibited arrival cannot change the rank of unrelated trials.
        declined=0
        accepted=None
        for ix in sorted(range(len(pool)),key=lambda ix:(not pool[ix]['arrival'],-pool[ix]['weight'])):
            # A failed prefix is being diagnosed by the outer release
            # solver. Do not re-solve its known earlier failure per branch.
            rows=parts[ix]
            if getattr(self,'recovering21',False):
                rows=[v for v in rows if v[1]>=self.a-self.kb.ticks(.45)]
            if i+1 in e.board.reduced:
                # A preparation has to last to the written resolution.
                # Extending a press can change which fingers may swap
                # *during* this figure. Reserve that span before accepting
                # a flourish. This copy never enters the played history.
                t=e.sl[i+1]
                stop=self.b+round(t.d*960)
                suspension=t.degrees[4]
                rows=[(x,stop if h==2 and y==self.b and m%12==suspension else y,m,h)
                      for x,y,m,h in rows]
            test=substitution15.solve(rows,self.tempo15,960)
            if test['passed']:
                if pool[ix].get('parallel_landing'):
                    declined+=1
                    continue
                accepted=pool[ix];break
            pool[ix]['fingering_failure']=test['failures'][0]['reason']
        # A tie into a reduced fourth can leave no finger for a new
        # diminution. Try the same obligations without new ornamentation
        # before returning an unplayable prefix to the full hand solver.
        if accepted is None and i+1 in e.board.reduced and i not in self.deny15:
            self.deny15.add(i)
            self.omit.add(i)
            self.log[-1].update(simplified=True,plain_before_fourth=True)
            return self.segment(i,*args)
        # If a prior release must be reconsidered, let the inherited exact
        # whole-run solver request that correction and rerun the policy.
        selected=accepted or max(eligible,key=lambda q:q['weight'])
        if declined:self.log[-1]['parallel_choices_declined']=declined
        if accepted is None:self.recovering21=True
        actual,cell,detail=self.enact(i,selected['grip'],selected['toward'],selected['variant'],args)
        if self.parallel21:raise NoReading(i,'replayed parallel arrival')
        assert actual==selected['contacts'] and detail==selected['texture'],('non-deterministic replay',i,actual,selected['contacts'], selected['grip'], selected['toward'], self.log[-1].get('action'))
        record=dict(through=opportunity['through'],span=opportunity['span'],
              prefix_ok=accepted is not None,reserved=selected['arrival'],choices=len(pool),legal=len(opportunity['reachable']),blocked=len(failures),
              choice=pool.index(selected),neutral=pool.index(max(pool,key=lambda q:q['prior'])),
              without_score=pool.index(max(pool,key=lambda q:q['prior']+q['contour'])),
              without_line=pool.index(max(pool,key=lambda q:q['prior']+q['delta'])),
              towards=selected['toward'],variant=selected['variant'],texture=detail,
              same_grip=len({tuple(r['grip'])for r in pool})<len(pool),
              prior=prefix.p.json()if prefix.p else None,heard=self.past21.json())
        if self.proof21:
            record.update(opportunity,pool=pool,failures=failures)
        if i in e.board.reduced and len(set(selected['grip']))==2:
            record['reduced_fourth']=sorted(set(selected['grip']))
        self.log[-1]['reader']=record

    def assign(self,actual,lead,detail):
        """Follow moving and held contacts across changes of density.
        Labels are local inferences. A part can persist through a rank change.
        """
        old=self.frame21;before=self.ids21
        now=actual.support
        new={}
        previous=before.get(old.lead)if old else None
        if old:
            if parallels(old.bass,old.support,actual.bass,now,actual.held,old.paths):
                raise NoReading(self.log[-1].get('i'),'parallel after keyboard edits')
            for a,b in links(old.support,now,actual.held,old.paths):
                new[b]=before[a]
        for key in now:
            if key not in new:
                self.identity21+=1;new[key]=self.identity21
        self.ids21=new
        detail.update(voices=[(m,new[m]) for m in now],carrier=new[lead],previous_carrier=previous,
                      exchange=bool(previous is not None and new[lead]!=previous))

    def project(self,i,events,quiet,mode):
        if self.support21:
            # Add a genuine fourth part only if the count model chose one.
            # All contacts still go through fingering and reset validation.
            for m in sorted(set(self.support21)-set(self.env.path[i])):
                t=self.a+min(self.kb.ticks(.046),(self.b-self.a)//8)
                u=self.b-min(self.kb.ticks(.076),(self.b-self.a)//6)
                events.append((t,u,m,'R','support',True))
        projected=super().project(i,events,quiet,mode)
        if self.return24:
            return parts24.offer(self,i,projected,required,parallels)
        return projected

    def arrange(self,i,events,quiet,mode):
        if getattr(self.env,'bar26',None) and self.kb.memory.spare(i):
            self.log[-1]['space26']=True
            return events
        if (getattr(self.env,'bar26',None) in ('local','unheard','pulse','layered')
                and any(h=='R' and z=='strand' for _,_,m,h,z,_ in events)):
            self.log[-1]['one_line26']=True
            return events
        if self.period21:
            import partlines
            proposal=partlines.realize(self,i,events,quiet)
            if proposal is not None:return proposal
        if self.response27:
            import joint27
            joint27.evidence(self,i,events,quiet)
        return super().arrange(i,events,quiet,mode)

    def support(self,i,events,quiet):
        if self.log[-1].get('period') or self.log[-1].get('one_line26') or self.log[-1].get('space26'):return events
        return super().support(i,events,quiet)

    def check_landings(self,i):
        """Inspect the post-finger contacts, before the old player learns anything."""
        e=self.env;row=self.log[-1];a=self.a;b=self.b
        keys=self.held+self.kb.notes[self.initial:]
        if row['prior']:
            m=row['prior'][1]
            if not any(n['hand']=='R'and n['m']==m and n['a']==a for n in keys):
                raise NoReading(i,'late bound arrival',m)
        if row['action']=='bind':
            m,dest=row['keys'][-2:]
            if m in e.carry[i+1] or (m in e.leave[i] and not any(
                (x,y)==(m,dest)for role,rank,x,y in self.promised21)):
                raise NoReading(i,'incompatible duties at the boundary',m,dest)
            if not any(n['hand']=='R'and n['m']==m and 0<=b-n['u']<=55 for n in keys):
                raise NoReading(i,'early release before landing',m)
            if self.guard_approaches and parallel_landing(
                    self.kb.notes,b,e.sl[i].b,e.sl[i+1].b,m,dest):
                self.parallel21=True
            last=self.kb.keys.get(dest)
            if last and self.kb.abs(b)<max(last['off']+49000*960,last['onset']+146000*960):
                raise NoReading(i,'key still occupied at promised landing',dest)
        for m in e.enter[i]:
            if not any(n['hand']=='R'and n['m']==m and n['a']==a for n in keys):
                if row.get('left_octave15')!=m:
                    raise NoReading(i,'late entry',m)
        for m in e.leave[i]:
            if not any(n['hand']=='R'and n['m']==m and n['u']==b for n in keys):
                raise NoReading(i,'early departure',m)
        for m in e.carry[i]:
            if not any(n['hand']=='R' and n['m']==m and n['a']<a<n['u'] for n in keys):
                raise NoReading(i,'tie lost',m)
        self.join21=self.allow_entry(i)
        if self.carry28 and self.join21:
            import carry28
            carry28.decide(self,i)

    def emphasis(self,i,r):
        if not self.support21:return 0.
        m=self.env.path[i][r]
        if m not in self.support21:return -30.
        # A preference for the projected part, not a ban on movement in a
        # neighbour. It can be impractical to move the busy finger twice.
        if self.chain23:return 0.
        j=self.support21.index(m)
        prob=self.detail21['lead_prob'][j]
        return math.log1p(prob+int(m==self.lead21))

    def decide(self,i,head,base,x):
        if self.response27 and head==0 and len(base)==2:
            import joint27
            base=joint27.gate(self,base,None)
        return super().decide(i,head,base,x)

    def bias13(self,i,base,cands):
        z=super().bias13(i,base,cands)
        if self.response27:
            import joint27
            z=joint27.gate(self,z,cands)
        return z

    def mass13(self,i,masses,cands):
        z=super().mass13(i,masses,cands)
        if self.support21:
            for j,q in enumerate(cands):z[j]+=self.emphasis(i,q['rank'])
        if self.response27:
            import joint27
            z=joint27.rank(self,z,cands)
        return z

    def decide14(self,i,head,base,features):
        if head==2 and self.support21 and len(base)==len(self.pool20):
            base=[b+self.emphasis(i,q['rank'])for b,q in zip(base,self.pool20)]
        return super().decide14(i,head,base,features)

    def ornament_choices(self,i,group,base):
        z=super().ornament_choices(i,group,base)
        if self.support21:
            for j,q in enumerate(group):z[j]+=self.emphasis(i,q[0])
        return z

    def allow_entry(self,i):
        """Can the hand make the *obligatory* next entry from these releases?

        The trial appends only owed contacts, for a short feasibility check.
        They are never sent to the keyboard or used as observations. Only the
        release of a free key in the current slot can be advanced.
        """
        if i+1>=len(self.env.sl):return True
        from fingers15 import releases
        env,kb,row=self.env,self.kb,self.log[-1]
        entering=set(env.enter[i+1]);held=env.carry[i+1]
        if self.due:entering.add(self.due[1])
        if not (entering or held):return True
        stop=self.b+kb.ticks(.075)
        live=[n for n in kb.notes if n['off']>=kb.abs(self.b)-410000*960]
        preview=[];fixed=set();minimum={};targets={}
        for n in live:
            x,y,m,h=voice15.parts((n,))[0];id_=(x,m,h)
            if h==2 and y==self.b and m in held:y=stop
            preview.append((x,y,m,h))
            if (h!=2 or y<=self.a or m in env.leave[i] or
                (row['action']=='bind' and m==row['keys'][-2] and self.b-y<=55)
                or row.get('handoff',{}).get('release')==y):
                fixed.add(id_)
            else:
                targets[id_]=n
                floor=.215 if m%12 in env.sl[i].must else .08
                minimum[id_]=max(self.a+round(floor*(self.b-self.a)),x+kb.ticks(.05))
        for m in entering:
            if m in held:return False
            preview.append((self.b,stop,m,2));fixed.add((self.b,m,2))
        if substitution15.solve(preview,self.tempo15,960)['passed']:return True
        edits=releases(preview,self.tempo15,960,protected=fixed,cut=self.a+kb.ticks(.05),minimum=minimum)
        if not edits:return False
        for x,y,m,h,u in edits:
            n=targets[x,m,h]
            assert self.a<u<y<=self.b
            n.update(u=u,off=kb.abs(u))
            row.setdefault('approach_release',[]).append([m,x,y,u])
        return True

def approaches(performance):
    """Local flags on bound melodic landings, from completed key contacts.

    Reports a conservative screen. The result is not a full part-writing
    assessment. Only a known obligate landing on the next bass qualifies.
    """
    notes=[dict(a=round(960*n['on']),u=round(960*n['end']),m=n['m'],
                hand=n['hand'],bass=n['bass']) for n in performance['actions']]
    slots=performance['structure']
    result=[]
    for j,row in enumerate(performance['voicelines']):
        if not row.get('prior') or j==0:continue
        a,b=slots[j-1:j+1]
        if a['b']==b['b']:continue
        prev=performance['voicelines'][j-1]
        x,y=prev['keys'][-2:]
        t=round(b['t']*960)
        if (parallel_landing(notes,t,a['b'],b['b'],x,y) and
                any(n['hand']=='R'and n['m']==y and n['a']==t for n in notes)):
            result.append(dict(slot=j,beat=b['t'],bass=[a['b'],b['b']],voice=[x,y]))
    return result

def realize(text,bass=None,**kwargs):
    """Realize figures with the frozen local reader, including historical lines.

    Pass the same key, meter, passes, finish, bpm, instrument and seed as
    play.perform. Set rh_options explicitly to run a component comparison.
    The separate V20 entry point play.perform keeps its original default.
    """
    from play import perform
    opts=dict(kwargs.pop('rh_options',None)or {})
    opts.setdefault('texture','selected')
    opts.setdefault('period',opts['texture']!='off')
    if not opts.get('guard_approaches'):
        return perform(text,bass=bass,right='reading',rh_options=opts,**kwargs)
    # Audition a complete ordinary pass first. Invalid intermediate
    # fingering drafts must not cause a clean performance to be rewritten.
    # No notes or probabilities from this pass enter a guarded replay.
    initial=None
    try:
        initial=perform(text,bass=bass,right='reading',
                        rh_options=dict(deepcopy(opts),guard_approaches=False),**kwargs)
    except NoReading:
        pass
    if initial is not None and not approaches(initial):
        initial['reader'].update(guard_approaches=True,unchanged_after_check=True)
        return initial
    guarded=perform(text,bass=bass,right='reading',rh_options=opts,**kwargs)
    if approaches(guarded):raise NoReading('unresolved parallel landing')
    return guarded

def local(text,bass=None,**kwargs):
    """Continuation reader without the separate count, lead and period heads."""
    options=dict(kwargs.pop('rh_options',None) or {})
    for k,v in dict(continuation='selected',texture='off',period=False,patterns=True).items():
        if options.setdefault(k,v)!=v:
            raise ValueError(f'Use reader.realize to change {k}')
    return realize(text,bass=bass,rh_options=options,**kwargs)


def chains(text,bass=None,**kwargs):
    '''Use the contact-trained support policy on the local reader.'''
    opts=dict(kwargs.pop('rh_options',None) or {})
    opts.setdefault('chain23','selected')
    return local(text,bass=bass,rh_options=opts,**kwargs)


def reentry(text,bass=None,**kwargs):
    '''R009 voice placement over the unchanged R008 chain player.'''
    opts=dict(kwargs.pop('rh_options',None) or {})
    opts.setdefault('return24','selected')
    return chains(text,bass=bass,rh_options=opts,**kwargs)


def answers(text,bass=None,**kwargs):
    '''Study two responses to a moving line over measured repeats.'''
    opts=dict(kwargs.pop('rh_options',None) or {})
    opts.setdefault('bar26','open')
    opts.setdefault('response27','selected')
    opts.setdefault('mobile24',True)
    opts.setdefault('guard_approaches',True)
    return chains(text,bass=bass,rh_options=opts,**kwargs)

def sustain(text,bass=None,**kwargs):
    """Study optional common-tone holds in a complete performance."""
    opts=dict(kwargs.pop('rh_options',None) or {})
    opts.setdefault('carry28','memory')
    opts.setdefault('mobile24',True)
    opts.setdefault('guard_approaches',True)
    return chains(text,bass=bass,rh_options=opts,**kwargs)

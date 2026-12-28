"""Plan the two-course hand before issuing any notes. No new keyboard reading."""
from copy import deepcopy
from hands import pitches
from second_guard import reroute
from second_rank import features, model, rank

EPS=1.e-9


class Plan:
    def __init__(self,c,source,replace=None,*,length=None,allocate=False):
        self.c=c
        self.source=source
        self.length=length
        self.allocate=allocate
        self.replace=replace or {}
        self.sites={}
        self.receipts={}

    def supported(self,key,on,off):
        # Keyboard voices can roll in after the bass. Require a real overlap
        # inside this articulation rather than exact synchronization.
        return any(m%12==key%12 and min(b,off)-max(a,on)>=.030-EPS
                   for m,a,b,_ in self.source)

    def voiced(self,grip,group):
        return any(self.supported(key,on,off) for key,on,off,tag in group
                   if ((tag>>1)&7)==grip[1][0])

    def before(self,grip,i,span,connected,s,active,prev,elapsed,eligible,inside,choose):
        if i in self.replace:
            grip,proof=self.replace[i]
            self.receipts[i]=proof
        if (self.allocate and not self.replace and eligible and inside and prev and s.text in ('_','53','6','63')
                and .42<span<=3. and s.b==pitches('viol',grip)[0]):
            other=choose('viol',s,prev,elapsed,active,None,len(grip)==1,s.b)
            if len(other)+len(grip)==3 and grip[0]==other[0]:
                both=grip if len(grip)==2 else other
                self.sites[i]=(both,span,connected,s.text)
        return grip

    def prepare(self,grip,i,parts,bass,each,body,limit,register,state,start,span,
                connected,s,lift,boundaries,choose):
        # A very short next single is known without any new random draw.
        j=i+1
        if j>=min(limit,body) or j in boundaries or self.c.get('form'):
            return grip
        slot=j%each
        if len(parts[slot])!=1 or slot in self.c.get('silent',[]) or any(
                h[0]==slot for h in self.c.get('hands',[])):
            return grip
        next_at=bass[j]
        duration=(bass[j+1] if j+1<len(bass) else self.length)-next_at
        if duration>.15:
            return grip
        _,n=parts[slot][0]
        def following(pair):
            hand=choose('viol',n,pair,span,(),None,False,register[n.b])
            return dict(grip=hand,start=next_at,span=duration,connected=connected,strong=n.beat==0)
        pair=reroute(grip,state,start,span,connected,s.beat==0,lift,following,
                     allow_return=self.supported)
        if pair!=grip:
            self.receipts[i]=dict(action='change courses',original=grip)
        return pair

    def observe(self,i,grip,info,offer):
        if offer or info['slur'] or i in self.receipts:
            self.sites.pop(i,None)
        if i in self.receipts:
            info['second']=self.receipts[i]

    def swaps(self,result):
        weights=model()
        if weights is None:
            return []
        trace=result['trace']
        grips=trace['grips']
        boundaries={n for row in trace.get('sections',[]) for n in (row['first'],row['stop'])}
        sites=[]
        for j in range(1,len(grips)-2):
            a,g,b,n=grips[j-1:j+3]
            i=g['event']
            if i not in self.sites or i in boundaries or i+1 in boundaries:
                continue
            both,span,connected,symbol=self.sites[i]
            if (a['event']+1!=i or b['event']!=i+1 or n['event']!=i+2 or
                    any(len(v['shape'])!=1 or v.get('echo') or v['division'] or v['slur']
                        for v in (a,b)) or g.get('interior') or g.get('echo')):
                continue
            dur=n['at']-b['at']
            if not .125<=dur<=1.5 or max(abs(g['written']-h['written']) for h in (a,b))>9:
                continue
            pc=pitches('viol',both)[1]%12
            start=g['strokes'][0]['on']
            end=g['until']
            # Consider only well-established support over most of this host.
            x=start; support=0.
            for on,off in sorted((on,off) for m,on,off,_ in self.source if m%12==pc):
                support+=max(0.,min(off,end)-max(on,x))
                x=max(off,x)
                if x>=end:
                    break
            if support<.75*(end-start):
                continue
            value=rank(weights,features(a['shape'],both,b['shape'],span,dur,connected))
            sites.append((i,g,both,value,symbol))
        pairs=[]
        for left,right in zip(sites,sites[1:]):
            i,g,_,r,s=left
            j,h,_,t,f=right
            if (j-i>8 or j-i<2 or s!=f or any(i<n<=j for n in boundaries)
                    or h['at']-g['at']>10 or len(g['shape'])+len(h['shape'])!=3):
                continue
            gain=(t-r) if len(g['shape'])==2 else (r-t)
            if gain<=0:
                continue
            mapping={}
            for k,old,both,_,_ in (left,right):
                add=len(old['shape'])==1
                mapping[k]=(both if add else both[:1],
                            dict(action='add' if add else 'thin',pair=[i,j],gain=gain))
            pairs.append((gain,mapping))
        return [mapping for _,mapping in sorted(pairs,key=lambda p:-p[0])]


def cost(grips):
    return sum(g['delay_s']*(1/(h['at']-g['at'])+.2) for g,h in zip(grips,grips[1:]))


def permitted(initial,candidate,mapping):
    a=initial['trace']['grips']
    b=candidate['trace']['grips']
    if len(a)!=len(b) or cost(a)<=cost(b)+EPS:
        return False
    if initial['trace'].get('sections')!=candidate['trace'].get('sections'):
        return False
    for g,h in zip(a,b):
        i=g['event']
        if (g['shape'][0]!=h['shape'][0] or g['at']!=h['at'] or
                any(g.get(f)!=h.get(f) for f in ('slur','division','echo','overFingerboard','interior','upperExit'))
                or h['delay_s']>g['delay_s']+.008+EPS):
            return False
        if i in mapping:
            if h['shape']!=mapping[i][0]:
                return False
        elif g['shape']!=h['shape']:
            return False
        if [s['direction'] for s in g['strokes']]!=[s['direction'] for s in h['strokes']]:
            return False
    return True


def guard(c,result,render,*,finish=None):
    """Keep every established placement. Only check support and refusal."""
    return project(c,result,render,allocate=False,finish=finish)


def project(c,result,render,*,allocate=True,finish=None):
    # The reader's harmony and tempo are immutable. Preview on private state,
    # and publish just one complete realization, including its actual hand.
    def proposal(mapping=None):
        plan=Plan(c,result['notes'],mapping,length=result['length'],allocate=allocate)
        item=dict(result,trace=deepcopy(result.get('trace',{})))
        hand=render(item,plan)
        return item,plan,hand
    try:
        first,plan,hand=proposal()
    except ValueError as exc:
        if str(exc)!='Viol: insufficient time for string or hand change':
            raise
        # A changed exit plane can make a very short following attack fail.
        # Retry the unchanged physical projection on the very same offer.
        return (finish or render)(result,None)
    for mapping in (plan.swaps(first)[:1] if allocate else ()):
        try:
            variant,alternate,end=proposal(mapping)
        except ValueError as exc:
            if not str(exc).startswith('Viol: '):
                raise
            continue
        if (permitted(first,variant,mapping) and
                (not c.get('continuation') or hand==end)):
            first,plan,hand=variant,alternate,end
    if finish:
        grips=first['trace']['grips']
        if grips and len(grips[-1]['shape'])==1 and not grips[-1]['shape'][0][1]:
            # Replay only the selected placement on the original clock.
            # Preserve the same random draws with a clean planning state.
            chosen=Plan(c,result['notes'],plan.replace,length=result['length'],allocate=allocate)
            return finish(result,chosen)
    result.update(first)
    return hand

"""Return through another part of the same moving grip. Keep the figure and the clock."""
from contextlib import contextmanager
from contextvars import ContextVar
from itertools import permutations
from functools import lru_cache
from math import log,exp
import numpy as np
from r029.join29 import require
from r064 import law64

MODES=('circle','fan','arc')
MINIMUM=25
_moving=ContextVar('turning155',default=False)

@contextmanager
def trial():
    token=_moving.set(True)
    try:yield
    finally:_moving.reset(token)

@lru_cache(256)
def orders(keys,mode):
    """Circular motion, a return across the inner finger, or a folded sweep."""
    base=[]
    if mode=='circle'and len(keys)==3:
        a,b,c=keys
        base=[(a,b,c),(c,b,a)]
    if mode=='fan'and len(keys)==3:
        base=[(b,a,c,a,b,c)for a,b,c in permutations(keys)]
    if mode=='arc':
        # When there is an octave, a shorter arch can hang from either side.
        for k in range(len(keys)-2):
            a,b,c=keys[k:k+3]
            base.extend([(a,b,c,b),(a,b,a,b,c,b),(a,b,c,b,c,b)])
        if len(keys)==4:base.append(keys+keys[-2:0:-1])
    return tuple(sorted({t[k:]+t[:k]for t in base for k in range(len(t))}))

def weight(seq,where,forecast):
    """Estimate the entering turn and the way back, using only movement so far."""
    from r064.guide64 import context
    score=0.
    for j in sorted(set(where)):
        x=context(seq[max(0,j-9):j])
        d=seq[j]-seq[j-1]
        if len(x)>=2 and 0<abs(d)<=9:
            p=forecast(x)
            score+=log(max(.02,p[law64.family(x[-1],d)]))
    return score

def replies(seq,a,b,vocab,forecast):
    # Keep both sides of a crossing, and do not introduce an octave leap.
    # A short return can lean twice. Longer rocking is a different gesture.
    original=seq[a:b]
    seen=set()
    for pattern in vocab:
        reply=(pattern*((b-a)//len(pattern)+1))[:b-a]
        if reply in seen:continue
        seen.add(reply)
        delta=[j for j,(m,x)in enumerate(zip(original,reply))if x!=m]
        if len(delta)<max(2,len(reply)//4):continue
        phrase=seq[a-4:a]+list(reply)+seq[b:b+4]
        steps=[abs(y-x)for x,y in zip(phrase,phrase[1:])]
        if any(d==0 or d>9 for d in steps[3:-3]):continue
        if any(len(set(phrase[k:k+5]))<3 for k in range(len(phrase)-4)):continue
        # Keep a third key present in each part of a fan or circle.
        if any(len(set(reply[k:k+6]))<3 for k in range(max(0,len(reply)-5))):continue
        v=seq[:a]+list(reply)+seq[b:b+2]
        first=a+delta[0];last=a+delta[-1]
        score=weight(v,(first,first+1,last+1,last+2),forecast)
        # Temper the motion forecast, since the score evidence alone cannot
        # tell us how long a player stays on the same harmony.
        yield reply,exp(.38*score-.13*sum(max(0,d-6)for d in steps[3:-3]))

def opening(seq,a,b,words,forecast,draw):
    offers=list(replies(seq,a,b,words,forecast))
    z=sum(s for _,s in offers)*draw
    for reply,s in offers:
        z-=s
        if z<=0:return list(reply)

def reserve(times,extra,choices):
    blocked=set()
    pos={t:j for j,t in enumerate(times)}
    # Preserve both keys tested by the grouping predictor, including any
    # rejected draw, and the adjacent keys around an actual second finger.
    for t,*rest in [*extra,*choices]:
        j=pos[t]
        blocked.update(range(j-2,j+2))
    return blocked

def propose(line,tail,times,extra,choices,seed,event,mode,attempt,forecast=None):
    if len(line)<MINIMUM or mode not in MODES:return line,[]
    forecast=forecast or law64.forecast
    keys=tuple(sorted(set(line[:-2])))
    vocab=orders(keys,mode)
    if not vocab:return line,[]
    n=len(line)
    rng=np.random.default_rng([seed,event,155061,attempt])
    used=reserve(times,extra,choices)
    seq=list(line)
    # Start from the actual preceding movement. The first full turn and
    # last six keys of this position, including any elision, are fixed.
    old=tail[-9:]
    beginning=6
    spans=[]
    end=n-6
    while beginning+6<=end:
        while beginning in used:beginning+=1
        stop=beginning
        while stop<end and stop not in used:stop+=1
        if stop-beginning<6:
            beginning=stop+1
            continue
        a=beginning+int(rng.integers(min(6,stop-beginning-5)))
        b=min(stop,a+int(rng.integers(7,16)))
        # Avoid a periodic trigger from the beat or a fixed number of sweeps.
        reply=None
        draw=float(rng.random())
        for u in (b,b-1,b-2):
            if u-a<6:break
            reply=opening(old+seq,len(old)+a,len(old)+u,vocab,forecast,draw)
            if reply:break
        if reply:
            seq[a:u]=reply
            spans.append([a,u])
            beginning=u+int(rng.integers(5,12))
        else:beginning=a+1
    return seq,spans

def enter(p,i,bass,keys,times,line,base,contacts,tail,path,outgoing,mode,gate,final,articulate,shape,clear):
    if not _moving.get()or len(line)<MINIMUM or mode not in MODES:return
    import grips04
    from r064.guide64 import voices
    from r062 import motion62
    event=p.env.sl[i].event
    for k in range(3):
        seq,spans=propose(line,tail,times,contacts['extra62'],contacts['draws62'],p.env.seed,event,mode,k)
        if not spans:continue
        notes=articulate(times,p.b,seq,p.kb,gate=gate,final=final)
        if not notes:continue
        shape(p,notes,outgoing)
        for t,x in contacts['extra62']:
            notes=motion62.add(p.kb,notes,t,x,seq[times.index(t)])
            if not notes:break
        if not notes or voices(notes,keys,p.a,p.b)!=path:continue
        if clear(p,i,notes)and grips04.feasible(p,i,bass+notes):
            return seq,notes,dict(try155=k,answers=spans)

def check(seed,event,f,old):
    mark=f['move155']
    guide=f['guide64']
    seq=f['pitches']
    mode=f['mode']
    k=mark['try155']
    require(k in range(3)and f['route64']is None and mode in MODES and len(guide)>=MINIMUM,
            'invalid turn')
    z=f['cycle']
    require(z and all(m==z[i%len(z)]for i,m in enumerate(guide[:-2])),'lost moving guide')
    proposal,spans=propose(guide,old,f['times'],f['extra62'],f['draws62'],seed,event,mode,k)
    require(spans and mark==dict(try155=k,answers=spans) and proposal==seq and
            seq[:6]==guide[:6] and seq[-6:]==guide[-6:] and set(seq)==set(guide),
            'lost moving answer')

def parts(p):
    return {j:v['flow54'] for j,v in enumerate(p['voicelines'])if v.get('flow54')}

def changed(p):return any(f.get('move155')for f in parts(p).values())

def wanted(p,flow):
    return (flow and flow['mode']in MODES and
            any(len(f['pitches'])>=MINIMUM for f in parts(p).values()))

def preserve(p,q,detail,marks):
    """Accept only a complete occurrence of the earlier roll, with identical neighbors."""
    import keyaudit,reader
    require(detail==marks,'changed sectional plan')
    before=parts(p);after=parts(q)
    require(before.keys()==after.keys() and len(p['structure'])==len(q['structure']),'lost moving figure')
    for a,b in zip(p['structure'],q['structure'],strict=True):
        require(all(a[k]==b[k]for k in ('t','d','event','b','voicing','role','part')),'changed grip')
    edited=set()
    for j,f in after.items():
        g=before[j]
        require(all(g[k]==f[k]for k in ('mode','cycle','times','gate','extra62','draws62','parts64',
             'entry65','incoming','outgoing','guide64')),'changed attack or partner')
        if f.get('move155'):
            require(g['pitches']==f['guide64'],'different original movement')
            edited.update(f['times'][4:-4])
        else:require(f['pitches']==g['pitches'],'displaced earlier motion')
    def surrounding(a):
        notes,clock,ppq=keyaudit.decode(reader.verified54(a))
        return clock,ppq,[n for n in notes if n[3]!=2 or n[0]not in edited]
    require(surrounding(p)==surrounding(q),'changed hand or time outside the moving figure')
    old=p['round024'].get('join29');new=q['round024'].get('join29')
    if old is None and new is None:return
    require(bool(old and new),'lost incoming hand')
    require(all(old.get(k)==new.get(k) for k in ('before','pause_ms','keep','edits')),'changed approach')

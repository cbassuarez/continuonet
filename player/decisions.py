"""Expand a bass line, then sample the learned structural grip posterior."""
import numpy as np
from figures import read,Slot
from dataclasses import replace
import pitch,voices,cadence9,sixth19

def written(text,key,meter,bass,passes,finish):
    text=text.strip()
    if text.startswith('|:') and text.endswith(':|'):
        text=text[2:-2]
        if passes==1:passes=2
    score=read(text,key,meter,bass)
    sources=[score]*passes
    if finish:sources.append(read(finish,key,meter))
    line=' | '.join(q['text'] for q in sources)
    attacks=[];sl=[];markers=[];e=0.;part=0
    for j,q in enumerate(sources):
        if j<passes:markers.append(dict(start=e,id=j,texture='pass'))
        sl.extend(replace(s,t=s.t+e,event=s.event+len(attacks),cycle=min(j,passes-1)) for s in q['slots'])
        for k,(m,t,d,bflag) in enumerate(q['events']):
            segments=[]
            while part<len(sl) and sl[part].event==len(attacks):
                segments.append(sl[part]);part+=1
            s=segments[0]
            attacks.append(dict(b=m,d=d,on=t+e,family=s.role,accent=int(s.beat==0),multi=int(len(segments)>1),
                       alter=int(any(ch in '#bn' for u in segments for ch in u.text)),parts=[dict(tones=list(u.pcs)) for u in segments]))
        e+=q['length'];markers[-1]['end']=e
    for i,a in enumerate(attacks):
        a['di']=a['b']-attacks[i-1]['b'] if i else None
        a['do']=attacks[i+1]['b']-a['b'] if i+1<len(attacks) else None
    return score,sl,attacks,markers,line
def slots_for_score(score):
    sl=[]
    for i,e in enumerate(score):
        for j,part in enumerate(e['parts']):
            role=part['fam'] if part['explicit'] or part['fam']!='53' else '_'
            sl.append(Slot(e['b'],e['name'],e['on']+part['off'],part['d'],i,j,'',role,
                  tuple(part['tones']),tuple(part['required']),dict(zip(part['role'],part['tones'])),
                  e['sig'],0 if e['accent'] and not j else 1,local=len(sl)))
    return sl

def constraint(a,b,u,v,s):
    if voices.parallel(a,b,u,v):return 80.
    for p,q in voices.targets(a,b):
        if not any(x%12==p and y%12==q and x-y in (1,2) for x,y in zip(u,v)):return 80.
    if s and b.role!='7':
        for p,q in voices.targets(b,s):
            if p in a.pcs and not any(x==y and y%12==p for x,y in zip(u,v)):return 35.
    return cadence9.cost(a,b,u,v) if hasattr(a,"guarded") else 0.

def draw(odds,rng):
    w=odds/odds.sum()
    return int(rng.choice(len(w),p=w))
def grip_path(sl,home,seed,octaves=(),graph=None,excluded=None):
    # Condition a learned first-order pitch policy on the legal path.
    # Forward filtering and backward sampling avoids a single MAP loop.
    sequences=[];alphas=[];edges=[]
    model=pitch.load();rng=np.random.default_rng(seed+9089)
    for i,s in enumerate(sl):
        vs=vocabulary(s,home,octaves,i,excluded)
        if i==0:
            z=np.exp([-model.treble(s.role,s.b,v[-1]) for v in vs])
            # Fit the initial register to the marginal of the pitch model.
            z*=np.mean([[np.exp(-w) for w in model.costs(s,s,u,vs).values()] for u in vs],axis=0)
        else:
            a=sl[i-1];n=sl[i+1] if i+1<len(sl) else None
            matrix=[]
            layer=getattr(s,'sixth19',None) or getattr(a,'sixth19',None)
            for u in sequences[-1]:
                costs=(sixth19.costs if layer=='trained' else model.costs)(a,s,u,vs)
                matrix.append([costs[v]+constraint(a,s,u,v,n)+(sixth19.transition(a,s,u,v) if layer else 0.) for v in vs])
            e=np.exp(-np.asarray(matrix))
            edges.append(e)
            z=alphas[-1]@e
        alphas.append(z/z.sum());sequences.append(vs)
    if graph is not None:graph.extend((sequences,edges,alphas[0]))
    k=draw(alphas[-1],rng)
    path=[sequences[-1][k]]
    for i in reversed(range(len(edges))):
        k=draw(alphas[i]*edges[i][:,k],rng);path.append(sequences[i][k])
    return path[::-1]

def vocabulary(s,home,octaves,i,excluded=None):
    vs=pitch.choices(s.b,s.pcs,s.must,s.role,home)
    if getattr(s,'guarded',False):
        if getattr(s,'open_fifth',False):
            vs=tuple((m,m+7,m+12) for m in range(max(49,s.b+1),73) if m%12==s.b%12)
        else:
            required=set(s.must)
            for number in {7,4,6,9,3}&s.degrees.keys():required.add(s.degrees[number])
            strong=tuple(v for v in vs if required.issubset({m%12 for m in v}) and
                         not any(sum(m%12==s.degrees[n] for m in v)>1 for n in (4,7,9) if n in s.degrees))
            if strong:vs=strong
            # Deceptive V to VI often needs the third doubled. The bass
            # already supplies the root. Keep all explicit tones.
            if getattr(s,'arrival',None)=='evaded':
                third=s.degrees[3];fifth=s.degrees[5]
                if set(s.must)<={third,fifth}:
                    vs+=tuple((m,m+(fifth-third)%12,m+12) for m in range(max(49,s.b+1),73)
                              if m%12==third)
    if getattr(s,'sixth19',None):
        vs=sixth19.unisons(s,vs)
    if s.event in octaves:vs=tuple(v for v in vs if v[0]>s.b+12)
    if excluded and i in excluded:
        vs=tuple(v for v in vs if v not in excluded[i])
    if not vs:raise ValueError('No compatible grip for '+str(s))
    return vs

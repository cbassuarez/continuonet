"""Joint written pitch/time fragments with an observed next attack as target.

Call options() after selecting the two structural notes. A bound goal is
included at exactly span. An unbound goal belongs to the next event, with
room for rearticulation before it. All attacks are relative seconds. The
caller still owns voicing, previous key reset, lift times and microrhythm.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import groupby
from math import exp,log
from pathlib import Path
from statistics import mean
import json
import cadence9
from flourish11 import delta, differences, family, relation

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/division12.json'
REPORT=ROOT/'results/division12.json'
Q=96

def phase(t):
    return 0 if t%Q==0 else 1 if t%(Q//2)==0 else 2

def extract():
    """Also keep shorter and slower figures than flourish11.chains()."""
    from episodes8 import works,episode_spans
    segments=[(w['group'],w['id'],j,notes) for w in works() for j,notes in enumerate(w['passes'])]
    segments.extend(('couperin3','episodes',j,c['notes']) for j,c in enumerate(episode_spans()))
    seen=set()
    for group,name,j,notes in segments:
        key=(group,tuple(sorted(notes)))
        if key in seen:continue
        seen.add(key)
        active=[];line=[]
        for t,stack in groupby(sorted((round(a*Q),round(b*Q),m) for m,a,b in notes),key=lambda n:n[0]):
            new=list(stack);a,b,m=max(new,key=lambda n:n[2])
            active=[p for p in active if p[1]>a]+new
            if a<0 or any(p[2]>m for p in active):continue
            if line:
                prev,end,pitch=line[-1]
                if not 6<=a-prev<=144 or abs(a-end)>5 or not 1<=abs(m-pitch)<=7:line=[]
            line.append((a,b,m));line=line[-9:]
            for n in range(2,len(line)):
                # n sounding notes followed by the observed boundary attack.
                part=line[-n-1:]
                steps=[0];spell={0:part[0][2]}
                for x,y in zip(part,part[1:]):
                    k=steps[-1]+delta(x[2],y[2])
                    if abs(k)>4 or spell.setdefault(k,y[2])!=y[2]:break
                    steps.append(k)
                else:
                    order=sorted(spell.items())
                    if any(not 1<=(v-u)/(y-x)<=2 for (x,u),(y,v) in zip(order,order[1:])):continue
                    gaps=differences([x[0] for x in part])
                    if sum(gaps)>4*Q or max(gaps)>min(gaps)*10:continue
                    yield group,(name,j,part[0][0]/Q),tuple(steps),gaps,phase(a)

def category(gaps):
    """Written relationship of the last gap to the preceding groups."""
    if min(gaps)==max(gaps):return 'equal'
    if gaps[-1]>max(gaps[:-1]):return 'long_tail'
    if gaps[-1]<min(gaps[:-1]):return 'short_tail'
    if gaps[0]>max(gaps[1:]):return 'long_head'
    return 'mixed'

def contexts(steps,end):
    n=len(steps)-1
    yield ()
    yield (n,)
    yield (n,end)
    yield (n,end,steps[-1])
    yield (n,end,steps[-1],steps)

def fit(rows):
    counts=defaultdict(Counter)
    for _,_,steps,gaps,end in rows:
        y=category(gaps)
        for k in contexts(steps,end):counts[k][y]+=1
    return counts

def prior(counts,steps,end,y):
    p=.2
    for k,smooth in zip(contexts(steps,end),(1,8,16,32,12)):
        row=counts.get(k,{})
        p=(row.get(y,0)+smooth*p)/(sum(row.values())+smooth)
        yield p

def compare(rows):
    out={}
    for work in sorted(set(r[0] for r in rows)):
        other=fit([r for r in rows if r[0]!=work])
        z=[list(prior(other,s,e,category(g))) for w,_,s,g,e in rows if w==work]
        out[work]=dict(windows=len(z),nats=[mean(-log(x) for x in col) for col in zip(*z)])
    return out

def train(rows):
    counts=fit(rows)
    groups=defaultdict(list)
    for _,source,s,g,e in rows:groups[s,g,e].append(source)
    shapes=[]
    for (s,g,e),sources in sorted(groups.items()):
        p=list(prior(counts,s,e,category(g)))
        shapes.append(dict(steps=s,written_ticks=g,target_phase=e,score=sources[0],
                           count=len(sources),prior=round(p[2],7),id=len(shapes)))
    return shapes

@lru_cache(1)
def load():
    index=defaultdict(list)
    for r in json.loads(MODEL.read_text()):
        s=tuple(r['steps']);g=tuple(r['written_ticks'])
        leaps=frozenset(k for a,b in zip(s,s[1:]) if abs(a-b)>1 for k in (a,b))
        base=r['count']**.40*r['prior']**.18
        index[s[-1]].append((s,g,frozenset(s[:-1]),leaps,base,r))
        # A donor returning to its own starting note can settle on that
        # note before the next bass and sustain it for its recorded gap.
        if s[-2]==0:
            index[None].append((s,g,frozenset(s[:-1]),leaps,base,r))
    return index

@lru_cache(8192)
def pool(allowed,chord,target,bind,force):
    groups=defaultdict(list)
    donors=load().get(target,[])
    if target==0:donors=donors+load().get(None,[])
    for s,g,need,leaps,base,r in donors:
        if not need<=allowed:continue
        # The target can be outside this figure. Any interior leap needs
        # chord endpoints. A leap to the next chord can leave only a chord.
        if leaps and any(k not in chord for x,y in zip(s[:-2],s[1:-1]) if abs(y-x)>1 for k in (x,y)):continue
        can=bind and not force and s[-1]==target and abs(s[-1]-s[-2])==1
        if not can and (s[-2] not in chord or force and s[-2]!=0):continue
        seq=s if can else s[:-1]
        if len(seq)>8:continue
        groups[seq,can].append((g,base,r))
    return list(groups.items())

def timing(g,notes,chord,span,bind):
    # Constrained projection. Leave the written gaps intact wherever they
    # fit. Allocate displaced time to chord tones in written proportions.
    low=[.09]*len(g)
    if not bind:low[-1]=.165
    if sum(low)>span+1e-9:return
    total=sum(g)
    raw=[span*d/total for d in g]
    gaps=[max(l,min(x,span if m%12 in chord else .17)) for m,l,x in zip(notes,low,raw)]
    diff=span-sum(gaps)
    if diff>1e-9:
        shares=[d if m%12 in chord else 0 for m,d in zip(notes,g)]
        mass=sum(shares)
        gaps=[x+diff*q/mass for q,x in zip(shares,gaps)]
    elif diff< -1e-9:
        free=sum(gaps)-sum(low)
        gaps=[x+diff*(x-a)/free for x,a in zip(gaps,low)]
    adjustment=sum(abs(a-b) for a,b in zip(gaps,raw))/span
    return gaps,adjustment

def options(s,home,dest,valid,span,*,can_bind=False,must_return=False,reserved=(),
            following=(),previous=(),limit=12):
    if span<.18 or limit<=0 or getattr(s,'terminal',False) or home%12 not in s.pcs:return []
    banned=cadence9.excluded(s)
    ok={k:m for k,m in valid.items() if s.b<m<=84 and m%12 not in banned and (m==home or m not in reserved)}
    if ok.get(0)!=home or len(ok)<2:return []
    if dest is None:dest=home;can_bind=False
    target=next((k for k,m in valid.items() if m==dest),None)
    if target is None:
        # A new accidental may be unavailable until the next bass.
        near={k+(1 if dest>m else -1) for k,m in ok.items() if 1<=abs(dest-m)<=2}
        if len(near)!=1:return []
        target=next(iter(near))
        if target in ok:return []
    tones=frozenset(k for k,m in ok.items() if m%12 in s.pcs)
    bind=bool(can_bind and dest not in reserved)
    candidates=pool(frozenset(ok),tones,target,bind,bool(must_return))
    previous=tuple(previous or ())
    quarter=max(.05,float(s.d))
    end=phase(round((s.beat+quarter)*Q))
    proposals={}
    for (steps,bound),donors in candidates:
        seq=steps[:-1] if bound else steps
        if span<.09*len(seq)+(.0 if bound else .075)-1e-8:continue
        notes=tuple(ok[k] for k in seq)
        if max(notes)-min(notes)>12 or any(x in reserved for x in notes[1:]):continue
        if bound and notes[-1] in following:continue
        sustained=not bound and notes[-1]==dest
        full=notes if sustained else notes+(dest,)
        if any(not 1<=abs(d)<=7 or abs(k)==1 and abs(d)>2
               for d,k in zip(differences(full),differences(seq+(target,)))):continue
        if not bound and abs(dest-notes[-1])>4:continue
        if any(abs(a-b)>2 and (a%12 not in s.pcs or b%12 not in s.pcs)
               for a,b in zip(notes,notes[1:])):continue
        keys=full if bound else notes
        fam='pair' if len(steps)==2 else 'return' if steps[-1]==0 else family(steps)
        rel=relation(steps,previous)
        for g,base,r in donors:
            result=timing(g,notes,s.pcs,span,bound)
            if result is None:continue
            gaps,warp=result
            weight=base*exp(-.92*abs(log(sum(g)/(Q*quarter)))-.74*(r['target_phase']!=end)-3.2*warp)
            weight*=1.25 if bound else 1.
            weight*=1.1 if rel in ('extend','new_tail','invert') else 1.
            signature=steps,tuple(round(d/span,5) for d in gaps)
            if signature in proposals and proposals[signature][0]>=weight:continue
            proposals[signature]=(weight,fam,keys,steps,bound,rel,r,gaps)
    by_rank=sorted(proposals.values(),key=lambda row:-row[0])
    selected=[];seen=set()
    for row in by_rank:
        mode=(row[1],category(row[-2]['written_ticks']))
        if mode in seen:continue
        seen.add(mode);selected.append(row)
        if len(selected)==limit:break
    if len(selected)<limit:
        selected.extend([t for t in by_rank if t not in selected][:limit-len(selected)])
    out=[];total=sum(row[0] for row in selected)
    for weight,fam,keys,steps,bound,rel,r,gaps in selected:
        on=[0.]
        for d in gaps[:-1]:on.append(on[-1]+d)
        if bound:on.append(span)
        source=dict(score=r['score'],target_step=target,donor_next_step=r['steps'][-1],written_ticks=r['written_ticks'],
                    target_phase=r['target_phase'],count=r['count'])
        out.append(dict(keys=keys,steps=list(steps),on=on,bind=bound,weight=weight/total,
                   family=fam,id=r['id'],relation=rel,source=source,rhythm=[x/span for x in gaps]))
    return out


def check():
    import figures,poly10,voices
    count=Counter();shapes=set();rhythms=set()
    for key,text in [('C','C3:53 F3:53 G2:7 C3:53'),('Dm','D3:53 F3:6 G3:53 A2:54 A2:5#3 D3:53'),
                     ('Gm','G3:b3 F3:6 D3:n3 Eb3:53 C3:b3 C#3:65n3 D3:54 D2:5#3 G2:b3')]:
        slots=figures.read(text,key)['slots']
        for s,t in zip(slots,slots[1:]):
            grips=voices.layouts(s.b,tuple(s.pcs),tuple(s.must),s.role,None)
            nexts=voices.layouts(t.b,tuple(t.pcs),tuple(t.must),t.role,None)
            for v,_ in grips:
                w=min((g for g,_ in nexts),key=lambda g:sum(abs(a-b) for a,b in zip(g,v)))
                m=v[-1];dest=w[-1]
                valid={k:p for k,p in poly10.scale(s,m).items() if v[1]<p<=min(84,v[0]+12)}
                for span in (.38,.72,1.2,2.):
                    for force in (False,True):
                        rows=options(s,m,dest,valid,span,can_bind=dest not in v[:-1],must_return=force,
                                     reserved={t.b},following=w)
                        count['contexts']+=1
                        if rows:
                            count['contexts_with_options']+=1
                            assert abs(sum(x['weight'] for x in rows)-1)<1.e-7
                        for row in rows:
                            p=row['keys'];on=row['on'];bind=row['bind'];steps=row['steps']
                            gaps=[q*span for q in row['rhythm']]
                            assert 2<=len(p)==len(on)==len(steps)<=8 and p[0]==m and on[0]==0.
                            assert min(gaps)>=.089999 and abs(sum(gaps)-span)<1.e-7
                            assert all(abs(a-b)<1.e-7 for a,b in zip(differences(on),gaps))
                            assert not force or not bind and p[-1]==m
                            if bind:
                                assert p[-1]==dest and abs(on[-1]-span)<1.e-7 and abs(p[-2]-dest)<=2
                            else:
                                assert span-on[-1]>=.16499 and p[-1]%12 in s.pcs
                            recent={}
                            for i,q in enumerate(p):
                                if q in recent:assert on[i]-recent[q]>.146
                                recent[q]=on[i]
                                if bind and i==len(p)-1:continue
                                assert q==valid[steps[i]] and q%12 not in cadence9.excluded(s)
                                if q%12 not in s.pcs:
                                    assert i and gaps[i]<=.17001
                                    assert abs(q-p[i-1])<=2 and abs(q-p[i+1])<=2
                            count['options']+=1;count[row['family']]+=1
                            count['bound']+=int(bind)
                            count['same_note_unbound']+=int(not bind and p[-1]==dest==m)
                            count['same_note_bound']+=int(bind and dest==m)
                            shapes.add(tuple(steps));rhythms.add(tuple(row['source']['written_ticks']))
    count['distinct_steps']=len(shapes);count['distinct_written_rhythms']=len(rhythms)
    for k in ('run','pair','return','same_note_bound','same_note_unbound','division'):assert count[k],(k,count)
    return dict(count)

def main():
    import sys
    if '--test' in sys.argv:
        print(check());return
    rows=list(extract())
    bank=train(rows)
    MODEL.write_text(json.dumps(bank,separators=(',',':')))
    result=dict(windows=len(rows),entries=len(bank),steps=len(set(s for _,_,s,_,_ in rows)),
          ticks_per_quarter=Q,by_work=Counter(w for w,*_ in rows),
          categories=Counter(category(g) for _,_,_,g,_ in rows),
          attacks_before_target=Counter(len(g) for _,_,_,g,_ in rows),
          extraction='Upper staff through episodes8.works and episode_spans. Drop exact repeat copies. Select highest attack without a higher held note. Consecutive notes must join within five ticks. Keep two to eight attacks and their next attack, signed diatonic approximations and all intervening written gaps. No reflections. Source coordinates are work, pass and local quarter.',
          prediction='Hold out a complete work group. Predict the relative gap category with nested smoothed counts. Columns are mean natural log loss for pooled, number of attacks, plus target phase, plus signed target step, plus full contour. Lower is better. Phase 0 is on a quarter, 1 on a half-quarter, 2 elsewhere.',
          held_out=compare(rows),
          method='Joint entries retain observed count and exact contour with written timings. The count-and-phase prior smooths relative rhythmic weight. Pitch-specific backoff was less predictive on three held-out works. Match requested written duration and target phase, project gaps into played seconds, penalize distortion. A same-key arrival can sustain a written return over its final gap. Source donor_next_step distinguishes this from a fresh target.',
          limits='Overlapping windows from four written works. Highest attacks can combine voices. Validation informed prior selection. No direct evidence about unwritten realizations or expressive microtiming. Legal options assume caller-supplied available keys and do not guarantee all later finger or cadence checks.',
          checks=check())
    REPORT.write_text(json.dumps(result,indent=1)+'\n')
    print(result['checks'])

if __name__=='__main__':main()

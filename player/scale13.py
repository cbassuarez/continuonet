"""Scalar divisions from written upper-staff attacks.

The player supplies a free pitch map and owns the next grip. Durations are
seconds from the home key. A bound target is played by the next figure.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import groupby
from math import exp,log
from pathlib import Path
from statistics import mean
import json
from division12 import Q,phase,category,timing
from flourish11 import delta,differences

ROOT=Path(__file__).resolve().parent
REPORT=ROOT/'results/scale13.json'
MODEL=ROOT/'models/scale13.json'

def run(steps):
    """Longest uninterrupted scalar segment, counted in notes."""
    d=differences(steps)
    n=i=0;direction=0;k=0
    for sign,group in groupby(d):
        width=len(list(group))
        if abs(sign)==1 and width+1>n:n,i,direction=width+1,k,sign
        k+=width
    if n<4:return None
    if n==len(steps):kind='scale'
    elif 0 in steps[1:] and steps[-1]==0:kind='turnback'
    elif i==0:kind='release' if abs(d[n-1])>1 else 'turnback'
    elif n+i==len(steps):kind='pickup'
    else:kind='turnback'
    return kind,n,direction,i

def extract():
    from episodes8 import works,episode_spans
    segments=[(w['group'],w['id'],j,notes) for w in works() for j,notes in enumerate(w['passes'])]
    segments.extend(('couperin3','episodes',j,c['notes']) for j,c in enumerate(episode_spans()))
    seen=set()
    for work,name,j,notes in segments:
        key=(work,tuple(sorted(notes)))
        if key in seen:continue
        seen.add(key)
        active=[];line=[]
        for t,chunk in groupby(sorted((round(a*Q),round(b*Q),m) for m,a,b in notes),key=lambda x:x[0]):
            attacks=list(chunk)
            a,b,m=max(attacks,key=lambda x:x[2])
            active=[q for q in active if q[1]>a]+attacks
            if a<0 or any(q[2]>m for q in active):continue
            if line:
                last,end,pitch=line[-1]
                if not 6<=a-last<=144 or abs(a-end)>5 or not 1<=abs(m-pitch)<=7:line=[]
            line.append((a,b,m));line=line[-14:]
            for n in range(2,len(line)):
                group=line[-n-1:]
                if a-group[0][0]>4*Q:break
                gaps=differences([x[0] for x in group])
                steps=[0];spell={0:group[0][2]}
                for x,y in zip(group,group[1:]):
                    k=steps[-1]+delta(x[2],y[2])
                    if abs(k)>7 or spell.setdefault(k,y[2])!=y[2]:break
                    steps.append(k)
                else:
                    order=sorted(spell.items())
                    if any(not 1<=(y-x)/(v-u)<=2 for (u,x),(v,y) in zip(order,order[1:])):continue
                    yield work,(name,j,group[0][0]/Q),tuple(steps),gaps,phase(a)

def context(target,total,end):
    d=min(5,abs(target))
    duration=sum(total>q for q in (48,96,144,192))
    return ['*',str(d),f'{d}/{duration}',f'{target}/{duration}/{end}']

def pulse(desc,n,end):
    kind,length,direction,_=desc
    return ['*',str(min(n,8)),f'{min(n,8)}/{kind}',f'{kind}/{direction}/{min(length,7)}/{end}']

def estimate(table,keys,y,classes):
    p=1/classes
    for k,smooth in zip(keys,(1,12,24,44)):
        row=table.get(k,{})
        p=(row.get(y,0)+smooth*p)/(sum(row.values())+smooth)
        yield p

def fit(rows):
    scale=defaultdict(Counter);rhythm=defaultdict(Counter)
    for _,_,s,g,e in rows:
        desc=run(s)
        for k in context(s[-1],sum(g),e):scale[k]['scale' if desc else 'other']+=1
        if desc:
            for k in pulse(desc,len(g),e):rhythm[k][category(g)]+=1
    return scale,rhythm

def compare(rows):
    report={}
    for work in sorted(set(w for w,*_ in rows)):
        scale,rhythm=fit([r for r in rows if r[0]!=work])
        a=[];b=[]
        for w,_,s,g,e in rows:
            if w!=work:continue
            desc=run(s)
            a.append(list(estimate(scale,context(s[-1],sum(g),e),'scale' if desc else 'other',2)))
            if desc:b.append(list(estimate(rhythm,pulse(desc,len(g),e),category(g),5)))
        loss=lambda x:[mean(-log(p) for p in v) for v in zip(*x)]
        report[work]=dict(windows=len(a),scales=len(b),scale_nats=loss(a),timing_nats=loss(b))
    return report

def train(rows):
    scale,rhythm=fit(rows)
    groups=defaultdict(list)
    for w,source,s,g,e in rows:
        desc=run(s)
        if desc:
            # Centre the proposed division on the scalar gesture itself.
            if len(s)-desc[1]>4 or desc[1]*2<len(s):continue
        elif len(s)==3 and differences(s) in ((1,1),(-1,-1)):
            desc=('approach',3,s[1],0)
        else:continue
        groups[s,g,e,desc].append(source)
    paths=[]
    for (s,g,e,desc),sources in sorted(groups.items()):
        prior=list(estimate(rhythm,pulse(desc,len(g),e),category(g),5))[2]
        paths.append(dict(steps=s,written_ticks=g,target_phase=e,score=sources[0],
                     support=len(sources),timing_prior=round(prior,7),id=len(paths)))
    return dict(scale_counts=scale,paths=paths)

@lru_cache(1)
def model():
    data=json.loads(MODEL.read_text());index=defaultdict(list)
    for row in data['paths']:
        s=tuple(row['steps']);g=tuple(row['written_ticks'])
        need=frozenset(s[:-1])
        leaps=frozenset(k for a,b in zip(s[:-2],s[1:-1]) if abs(a-b)>1 for k in (a,b))
        record=(s,g,need,leaps,row)
        index[s[-1]].append(record)
        if s[-2]==0:index[None].append(record)
    return data['scale_counts'],index

def goal(home,dest,valid):
    if dest==home:return 0
    exact=next((k for k,p in valid.items() if p==dest),None)
    if exact is not None:return exact
    near={k+(1 if dest>p else -1) for k,p in valid.items() if 1<=abs(dest-p)<=2}
    if len(near)==1:return next(iter(near))

def propensity(s,home,dest,valid):
    """Probability within the eligible written windows, conditional on distance."""
    target=goal(home,home if dest is None else dest,valid)
    table=model()[0]
    keys=['*'] if target is None else context(target,0,0)[:2]
    return list(estimate(table,keys,'scale',2))[-1]

@lru_cache(8192)
def eligible(allowed,chord,target,bind,force):
    rows=model()[1].get(target,[])
    if target==0:rows=rows+model()[1][None]
    out=[]
    for s,g,need,leaps,r in rows:
        if not need<=allowed or not leaps<=chord:continue
        bound=bind and not force and s[-1]==target and abs(s[-2]-target)==1
        if not bound and (s[-2] not in chord or force and s[-2]!=0):continue
        steps=s if bound else s[:-1]
        desc=run(steps)
        if not desc:
            if len(steps)!=3 or differences(steps) not in ((1,1),(-1,-1)):continue
            desc=('approach',3,steps[1],0)
        out.append((steps,g,bound,desc,r))
    return out

def options(s,home,dest,valid,span,*,can_bind=False,must_return=False,reserved=(),
            following=(),limit=10):
    if span<.18 or limit<=0 or home%12 not in s.pcs or getattr(s,'terminal',False):return []
    if dest is None:dest=home;can_bind=False
    if not 36<=dest<=84:return []
    target=goal(home,dest,valid)
    if target is None:return []
    ok={k:q for k,q in valid.items() if s.b<q<=84 and (q==home or q not in reserved)}
    if ok.get(0)!=home or len(ok)<2:return []
    chord=frozenset(k for k,v in ok.items() if v%12 in s.pcs)
    bind=bool(can_bind and dest not in reserved)
    scale_probability=propensity(s,home,dest,valid)
    quarter=max(.01,s.d)
    end=phase(round((s.beat+quarter)*Q))
    best={}
    for steps,g,bound,desc,r in eligible(frozenset(ok),chord,target,bind,bool(must_return)):
        if .09*len(g)+(.0 if bound else .075)>span+1.e-9:continue
        part=steps[:-1] if bound else steps
        notes=tuple(ok[k] for k in part)
        if any(q in reserved for q in notes[1:]) or max(notes)-min(notes)>12:continue
        if bound and notes[-1] in following:continue
        if not bound and abs(notes[-1]-dest)>4:continue
        keys=notes+(dest,) if bound else notes
        if any(not 1<=abs(b-a)<=7 or
               (abs(u-v)==1 and abs(b-a)>2) or
               (abs(a-b)>2 and (a%12 not in s.pcs or b%12 not in s.pcs))
               for a,b,u,v in zip(keys,keys[1:],steps,steps[1:])):continue
        result=timing(g,notes,s.pcs,span,bound)
        if result is None:continue
        gaps,warp=result
        fam,n,sign,start=desc
        weight=(r['support']**.43*r['timing_prior']**.24*
                exp(-1.2*abs(log(sum(g)/(Q*quarter)))-.62*(r['target_phase']!=end)
                    -3.5*warp-.23*(len(steps)-n)))
        if fam=='approach':weight*=.24
        signature=(steps,bound,tuple(round(x/span,5) for x in gaps))
        if signature not in best or best[signature][0]<weight:
            best[signature]=(weight,desc,keys,steps,bound,r,gaps)
    ranked=sorted(best.values(),key=lambda z:-z[0])
    # Let an independent caller choose direction and extent, even if a
    # frequently written short shape has many rhythmic variants.
    chosen=[];seen=set()
    for item in ranked:
        fam,n,sign,start=item[1]
        group=fam,sign,n>=5
        if group in seen:continue
        seen.add(group);chosen.append(item)
        if len(chosen)==limit:break
    if len(chosen)<limit:chosen.extend([z for z in ranked if z not in chosen][:limit-len(chosen)])
    total=sum(z[0] for z in chosen)
    result=[]
    for w,(fam,n,sign,start),keys,steps,bound,r,gaps in chosen:
        on=[0.]
        for x in gaps[:-1]:on.append(on[-1]+x)
        if bound:on.append(span)
        source=dict(score=r['score'],target_step=target,donor_next_step=r['steps'][-1],
                    target_phase=r['target_phase'],count=r['support'],written_ticks=r['written_ticks'],
                    timing_prior=r['timing_prior'],direction=sign,run_notes=n,run_start=start)
        result.append(dict(keys=keys,steps=list(steps),on=on,bind=bound,weight=w/total,
                    family=fam,id=100000+r['id'],relation='new',source=source,
                    scale_probability=scale_probability,rhythm=[x/span for x in gaps]))
    return result


def check():
    from types import SimpleNamespace
    c=Counter();outreach=set();returns=set();short=set()
    for root,mode in [(60,(0,2,4,5,7,9,11)),(62,(0,2,3,5,7,8,10))]:
        valid={k:root+12*(k//7)+mode[k%7] for k in range(-7,8)}
        for target in range(-7,8):
            for q in (.5,1.,1.5,2.):
                s=SimpleNamespace(b=root-24,pcs=tuple((root+n)%12 for n in mode[0:5:2]),d=q,beat=.5)
                for forced,button in [(False,True),(False,False),(True,False)]:
                    span=.65*q;dest=valid[target]
                    rows=options(s,root,dest,valid,span,can_bind=button,must_return=forced)
                    c['contexts']+=1
                    if rows:
                        c['with_options']+=1
                        assert abs(sum(x['weight'] for x in rows)-1)<1.e-7
                    for r in rows:
                        c['options']+=1;c[r['family']]+=1
                        source=r['source'];p=r['keys'];steps=r['steps'];on=r['on'];bound=r['bind']
                        assert r['weight']>0 and 0<r['scale_probability']<1
                        assert p[0]==root and on[0]==0. and len(p)==len(steps)==len(on)
                        assert len(source['written_ticks'])==len(p)-int(bound)
                        assert abs(sum(r['rhythm'])-1)<1.e-7 and min(differences(on))>=.08999
                        assert not forced or not bound and p[-1]==root
                        if bound:
                            assert button and p[-1]==dest and on[-1]==span and abs(p[-2]-dest)<=2
                            c['bound']+=1
                        else:assert p[-1]%12 in s.pcs and span-on[-1]>=.16499
                        if r['family']=='scale' and bound:outreach.add(target)
                        if target==0 and bound and source['run_notes']>=4:returns.add(source['direction'])
                        if abs(target)<3 and bound and source['run_notes']>=4:short.add(target)
                        start=source['run_start'];n=source['run_notes']
                        assert differences(steps[start:start+n])==(source['direction'],)*(n-1)
                        for i,x in enumerate(p):
                            assert valid[steps[i]]==x
                            if bound and i==len(p)-1:continue
                            if x%12 not in s.pcs:
                                assert abs(p[i+1]-x)<=2 and abs(p[i-1]-x)<=2
                                assert on[i+1]-on[i]<=.17001
    assert returns=={-1,1} and short=={-2,-1,0,1,2}
    assert {-7,7}<=outreach and c['approach']
    blocked=options(s,root,root,valid,1.5,can_bind=True,reserved=(valid[1],),following=(valid[-1],))
    assert blocked
    assert all(valid[1] not in r['keys'] and (not r['bind'] or r['keys'][-2]!=valid[-1]) for r in blocked)
    assert not options(s,root,root,{0:root},1.)
    return dict(counts=dict(c),straight_bound_targets=sorted(outreach),
                close_bound_targets=sorted(short),same_target_directions=sorted(returns))

def main():
    import sys
    if '--test' in sys.argv:
        print(check());return
    rows=list(extract())
    data=train(rows)
    MODEL.write_text(json.dumps(data,separators=(',',':')))
    desc=[run(s) for _,_,s,_,_ in rows]
    report=dict(windows=len(rows),scalar_windows=sum(bool(d) for d in desc),
        by_run_length=Counter(d[1] for d in desc if d),families=Counter(d[0] for d in desc if d),
        scale_by_absolute_distance_capped_at_five={k:v for k,v in data['scale_counts'].items() if k.isdigit()},
        donor_entries=len(data['paths']),held_out=compare(rows),checks=check(),
        source='Upper-staff attacks read from episodes8.works and episode_spans. Omit duplicate passes. At each onset take the highest new note unless a higher note sustains. Keep connected 3 to 14 attack windows over up to four quarters. Each move is one to seven semitones. Approximate scale steps by mapping 1 or 2 semitones to a step, then check consistent spellings and permit seven steps each way.',
        task='A scale is a segment of at least four consecutive notes moving in the same direction by diatonic step. Estimate its presence versus all other eligible windows. Candidate donors require the segment to occupy at least half the path with up to four framing notes. Three-note straight approaches are a separate low-weight option outside the positive class. No reflected training examples.',
        validation='Omit entire work groups. Report mean natural log loss per window. Scale columns are pooled, absolute target distance capped at five, plus duration, plus signed target and metrical placement. Timing columns predict equal, long or short tail, long head or mixed written gaps within scalar windows. Columns are pooled, gap count, plus framing, then direction, length and phase. These comparisons informed model selection.',
        runtime='Use distance for the propensity and gap count with framing for the rhythm prior. Retain observed paired gaps and pitch offsets. Weight support, timing prior, written span, target phase and gap distortion. Fit available seconds with 90 ms minimum, 170 ms passing limit and 165 ms final unbound allowance. The next figure owns a bound target. An early arrival at home may use the written tail after returning.',
        limits='Overlapping upper-staff windows from four written sources can combine voices. The estimated fraction is conditional on a connected eligible passage. It cannot estimate how often to divide a figured bass, whether the original bass permitted these notes or the preferred performed timing. Caller supplies available pitches and checks grip, harmony, recovery and binding.')
    REPORT.write_text(json.dumps(report,indent=1)+'\n')
    print(report['checks'])
if __name__=='__main__':main()

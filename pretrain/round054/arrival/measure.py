"""Separate exact pitches and overlap from attributed ranks and one-tick probes."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import groupby
from statistics import median
import os,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import D,PRE,LOCAL,paths,read,digest

def timer(tempo):
    assert tempo[0][0]==0
    def time(t):
        return sum(rate*(min(t,tempo[k+1][0] if k+1<len(tempo) else t)-a)
                   for k,(a,rate) in enumerate(tempo) if a<t)
    return time

def part(s,clock):
    a,z=s['start'],s['stop']
    def ms(t):return (clock(t)-clock(a))/960000
    def delta(u,v):return (clock(v)-clock(u))/960000
    def pair(u,v):return [round(ms(u),3),round(ms(v),3)]
    def total(ws):return round(sum(delta(u,v) for u,v in ws),3)
    grip=s['grip']
    pcs=set(m%12 for m in grip)
    upper=[x for x in s['contacts'] if x[3]==2]
    ends=sorted({x for r in s['contacts'] for x in r[:2] if a<x<z}|{a,z})
    def state(t):
        sounding=[r for r in s['contacts'] if r[0]<=t<r[1]]
        keys=sorted(m for _,_,m,h,*_ in sounding if h==2)
        bass=any(h==0 and m==s['b'] for _,_,m,h,*_ in sounding)
        return keys,bass
    spans=[(x,y,*state(x)) for x,y in zip(ends,ends[1:])]
    def cover(test):
        windows=[]
        for x,y,keys,bass in spans:
            if not test(keys,bass):continue
            if windows and windows[-1][1]==x:windows[-1][1]=y
            else:windows.append([x,y])
        return windows
    exact=cover(lambda keys,bass:bass and keys==grip)
    subset=cover(lambda keys,bass:bass and set(keys)>=set(grip))
    any_oct=cover(lambda keys,bass:bass and {m%12 for m in keys}>=pcs)
    duration=ms(z)
    probe=a+(z-a)//5
    present,bass=state(probe)
    lows=cover(lambda keys,b:b)
    complete_upper=cover(lambda keys,b:keys==grip)
    ambiguous=[r for r in upper if len(r[6])!=1 or r[7]!='assigned']
    full=present==grip and bass
    miss=[k for k in grip if k not in present]
    names={m:str(next((k for k,v in s['degrees'].items() if v==m%12),'other')) for m in grip}
    def deg(m):return names[m]
    def longest(ws):return round(max((delta(u,v) for u,v in ws),default=0),3)
    # Match every heard pitch to a physical contact, including a carry through the join.
    lines=[]
    conflicts=0
    for line in s['voices']:
        out=[]
        for key,x,y in line:
            hits=[r for r in upper if r[2]==key and r[0]<=x<y<=r[1]]
            if len(hits)!=1:conflicts+=1
            else:out.append((key,max(a,hits[0][0]),min(z,hits[0][1])))
        lines.append(out)
    actual={(r[2],max(a,r[0]),min(z,r[1])) for r in upper}
    attributed=Counter(n for L in lines for n in L)
    conflicts+=sum(attributed[key]!=1 for key in actual)
    def info(m):
        ws=cover(lambda keys,bass:m in keys)
        pre=[r for r in ws if r[1]<=probe]
        post=[r for r in ws if r[0]>probe]
        row=dict(key=m,degree=deg(m),coverage=total(ws),first=round(ms(ws[0][0]),3) if ws else None,
                 rank=grip.index(m),observed=bool(ws))
        if m not in miss:return row
        line=lines[grip.index(m)] if len(lines)>grip.index(m) else []
        left=pre[-1][1] if pre else a
        right=post[0][0] if post else z
        alt=[(k,x,y) for k,x,y in line if k!=m and x<right and y>left]
        # With no host on one side distinguish a delayed/absent principal from a turn.
        kind=('absent' if not ws else 'delayed' if not pre else 'ended' if not post else
              'neighbor' if len(alt)==1 and abs(alt[0][0]-m) in (1,2) else
              'other-return' if alt else 'release')
        old_tone=any(x<left and y==left and k==m for k,x,y in line)
        new_tone=any(x==right and y>right and k==m for k,x,y in line)
        checks=all(len([r for r in upper if r[2]==k and max(a,r[0])==x and min(z,r[1])==y and
                 r[6]==['v'+str(grip.index(m))]])==1 for k,x,y in alt)
        if any(r[0]<=right and r[1]>=left and 'v'+str(grip.index(m)) in r[6] for r in ambiguous):
            checks=False
        rank_evidence=checks and (old_tone or not pre) and (new_tone or not post) and not conflicts
        order=sorted(alt,key=lambda u:u[1])
        monophonic=all(x>=left and y<=right for _,x,y in alt) and all(x[2]<=y[1] for x,y in zip(order,order[1:]))
        if not rank_evidence or not monophonic:kind='ambiguous-'+kind
        others=set(grip)-{m}
        keep=cover(lambda keys,b:b and others<=set(keys))
        support=sum(delta(max(u,left),min(v,right)) for u,v in keep if u<right and v>left)
        sustained=all(any(h==track and m0==k and start<=left and end>=right
                           for start,end,m0,h,*_ in s['contacts']) for k,track in [(s['b'],0)]+[(n,2) for n in others])
        prior=[[x,y] for x,y in exact if y<=left]
        later=[[x,y] for x,y in exact if x>=right]
        substitute=[k for k,x,y in alt if x<=probe<y]
        row.update(kind=kind,gap=pair(left,right),length=round(delta(left,right),3),offsets=[k-m for k,x,y in alt],
           at_probe=[k-m for k in substitute],before=total(prior),after=total(later),support=round(support,3),
           stable=sustained,before_long=longest(prior),after_long=longest(later))
        return row
    voices=[info(m) for m in grip]
    roles=[deg(m) for m in miss]
    # The root can be carried even if its assigned upper key departs later.
    low=sum(delta(x,y) for x,y,keys,b in spans if b and len(set(keys)&set(grip))<=1)
    return dict(bass20=bass,bass=total(lows),bass_last=pair(*lows[-1])[1] if lows else None,
        ambiguous=len(ambiguous),upper=total(complete_upper),
        early_upper=present==grip,early_pcs=pcs<={m%12 for m in present},exact_ms=total(exact),long_ms=longest(exact),first_ms=pair(*exact[0])[0] if exact else None,
        covered_ms=total(subset),octave_ms=total(any_oct),duration=round(duration,3),full20=full,
        missing20=roles,extra20=[m for m in present if m not in grip],windows=[pair(x,y) for x,y in exact],
        probe=round(ms(probe),3),ranks=voices,conflicts=conflicts,thin_ms=round(low,3),
        fresh=sorted({r[5] for r in upper if r[0]>=a and r[5] not in ('place','spread','resolution')}))
def calculate(job,pos):
    clock=timer(job['tempo'])
    a,b=pos['approach'],pos['landing']
    j=b['start']
    assert a['stop']==j
    x=part(a,clock)
    y=part(b,clock)
    checks=[]
    if job['family']=='763':
        root=b['b']%12
        steps={0:0,5:-1 if job['degree']=='V' else -2,10:-3}
        if [m+steps.get((m-root)%12,999) for m in a['grip']]!=b['grip']:checks.append('ranks')
        if sum(1 for t,u,k,h,*_ in b['contacts'] if t<j<u and h==2 and k%12==root and k in a['grip'] and k in b['grip'])!=1:
            checks.append('hold')
        if any(r['coverage']+.001<v['duration']/5 for v in (x,y) for r in v['ranks'] if r['key']%12!=root):
            checks.append('moving key <20%')
    return dict(source=job['source'],index=job['index'],key=job['key'],design=job['design'],instrument=job['inst'],
        degree=job['degree'],family=job['family'],answer=job['answer'],slot=pos['slot'],role=pos['role'],
        checks=checks,approach=x,landing=y)

if __name__=='__main__':
    evidence=LOCAL/'evidence.jsonl'
    log=read(D/'capture.json')
    assert digest(evidence)==log['output'] and digest(D/'PLAN.md')==log['plan']
    assert all(digest(v)==log['inputs'][k] for k,v in paths.items())
    jobs=[json.loads(s) for s in evidence.read_text().splitlines()]
    old=read(paths['old'])['jobs']
    rows=[]
    for job in jobs:
        for n,pos in enumerate(job.get('positions',[])):
            row=calculate(job,pos)
            if job['source']=='fresh':
                orig=old[job['index']]['requested' if job['answer'] else 'ordinary']['positions'][n]
                for k in ('approach','landing'):
                    assert row[k]['full20']==orig[k][0] and abs(row[k]['exact_ms']-orig[k][1])<=.0011
            rows.append(row)
    (LOCAL/'measures.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    for source,answer in [('fresh',False),('fresh',True),('prior',False)]:
        group=[r for r in rows if r['source']==source and r['answer']==answer]
        print(source,answer,len(group),Counter(err for r in group for err in r['checks']))
        for k in ('approach','landing'):
            ss=[r[k] for r in group]
            print(k,'full20',sum(r['full20'] for r in ss),'zero',sum(r['exact_ms']==0 for r in ss),
                  'short',sum(r['exact_ms']<80 for r in ss),'missing',sum(not v['observed'] for r in ss for v in r['ranks']),
                  'conflicts',sum(r['conflicts'] for r in ss),Counter(v['kind'] for r in ss for v in r['ranks'] if 'kind' in v))

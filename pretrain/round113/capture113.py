"""Count attacks in the physical result, including the destination of each bound passaggio."""
import sys,json,gzip,math
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from contextlib import nullcontext
import numpy as np
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round106'),str(D.parent/'round104'),str(D.parent/'round112')]
from sections106 import run,pan,selection,verify,continued
import span112 as span
def offered(c):
    for k in range(c['passes']):
        key=[c['seed'],10603,k]if k else[c['seed'],540054]
        if .4<=np.random.default_rng(key).random()<.4+.29*c['florid']:return True
    return False
def cases(tag):
    if tag in ('selected','all','old','off','draw'):
        panel={'selected':'dev','all':'dev','old':'fresh'}.get(tag,tag)
        for t,c in selection(panel):
            if tag!='selected'or offered(c):yield t,c
    else:
        from trials113 import grounds
        yield from grounds(tag)

def run_length(items):
    skip=best=0;last=-2
    for i in sorted(set(items)):
        skip=1+(skip if i==last+1 else 0)
        best=max(skip,best)
        last=i
    return best

def audit(c):
    import reader,keyaudit
    from r106 import form106
    p=reader.chains(**c)
    verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    ms=lambda t:round(clock(t)/960000,3)
    points={(a,m)for a,b,m,h in ns if h==2}
    right=[(a,b,m,None)for a,b,m,h in ns if h==2]
    trace=p['round024']
    marked={};lines=[];slots=p['structure']
    tick=lambda s:round(s*960)
    inv=Counter()
    for i,(s,v)in enumerate(zip(slots,p['voicelines'],strict=True)):
        j=s['event'];z=v.get('passage113')
        if z:
            marked[i]=dict(z,event=j,kind=v.get('type'),decision=v.get('subdivision'),entry=v.get('entry14'))
            inv['offered']+=1
        if v.get('type')!='diminution':continue
        row=sorted((tick(a['on']),a['m'])for a in p['actions']if a['i']==i and
                a['hand']=='R'and a['kind'].startswith('diminution-') and (tick(a['on']),a['m'])in points)
        # A held first key contributes no new attack. Add a promised resolution
        # only when a new actual depression is in the MIDI at the next bass.
        x=tick(s['t']);end=tick(s['t']+s['d'])
        k=v['keys'][-1]
        arrival=(end,k)in points and v['action']=='bind' and i+1<len(slots) and slots[i+1]['event']!=j
        if len(row)<2:continue
        used=row+([(end,k)] if arrival else [])
        def good(u,v):return 1<=abs(u[1]-v[1])<=2
        steps=sum(good(u,v)for u,v in zip(used,used[1:]))
        moves=span.motion([(t,[(m,1)])for t,m in used],960)[0]
        lines.append(dict(i=i,j=j,rank=v['rank'],issued=len(row),begin=ms(x),end=ms(end),
           notes=[[ms(t),m]for t,m in used],scalar=moves,steps=steps,bind=arrival,
           asked=bool(z),stepIn=bool(arrival and good(*used[-2:])),name=v['family']))
    # A connected pair must move at both sides, with two actual upper keys
    # each, neighboring changes of bass, and no large hole in elapsed time.
    pairs=[]
    for a,b in zip(lines,lines[1:]):
        if a['j']+1!=b['j']or a['i']+1!=b['i']or min(a['steps'],b['steps'])<2:continue
        la,lb=a['notes'],b['notes']
        if la[-1]==lb[0]:la=la[:-1]
        pitch=abs(lb[0][1]-la[-1][1])
        gap=lb[0][0]-la[-1][0]
        # Count the long wait after a resolution too.
        if len(lb)>1:gap=max(gap,lb[1][0]-lb[0][0])
        pairs.append(dict(i=a['i'],j=a['j'],same=a['rank']==b['rank'],gap=round(gap,3),pitch=pitch,
            heard=bool(pitch<=2 and 0<gap<=520 and (a['scalar']or b['scalar']))))
    at=lambda j:form106.at(p,j)
    busy=[]
    for j in range(len(p['bass'])):
        x,end=at(j),at(j+1)
        upper=span.upper(right,x,end,960,.06*(end-x)*960000000/(clock(end)-clock(x)))
        busy.append(upper[:4])
    cadences=[]
    for row in p['cadential']['cadences']:
        i=row['arrival'];s=slots[i]
        x=tick(s['t']);end=tick(s['t']+s['d'])
        cadences.append(dict(kind=row['kind'],i=i,bass=s['b'],pcs=s['pcs'],level=row['level'],
                 attacks=sum(x<=t<end for t,m in points),t=ms(x)))
    return dict(chosen=offered(c),seed=c['seed'],n=len(ns),right=len(right),sha=trace['sha256'],
            hands=pan.fp(p['fingering']['assignments']),tempo=pan.fp(tempo),grips=pan.fp([s['voicing']for s in slots]),
            tones=p['key'],busy=busy,marks=marked,lines=lines,pairs=pairs,cadences=cadences,
            series=run_length(q['j']for q in lines if q['steps']>=2),
            span=max((1+run_length(q['j']for q in pairs if q['heard'])),0)if any(q['heard']for q in pairs)else 0,
            variation=trace.get('variation106',[]),roll=trace.get('performance54',{}).get('roll'),
            bass=trace.get('bass104',[]),end=ms(at(len(p['bass']))))
def out(v,tag,mode):
    return L/f'{v}-{tag}-{mode}.json.gz'
def load(v,tag,mode='full'):
    doc=json.loads(gzip.decompress(out(v,tag,mode).read_bytes()))
    assert doc['archive']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert doc['cases']==pan.fp(list(cases(tag)))
    return doc['rows']
def capture(v,tag,mode='full'):
    jobs=list(cases(tag));spec=run.init(v)
    trial=nullcontext()
    if mode=='cold':
        from r113 import passage113
        trial=patch.object(passage113,'chance',lambda base,hist:passage113.activity112.probability(base,[]))
    elif mode!='full':raise ValueError(mode)
    rows=[];tally=Counter()
    with trial:
        for k,(t,c)in enumerate(jobs):
            try:row=audit(c)
            except ValueError as e:
                row=dict(error=str(e)[:150]);tally['failed']+=1
            else:
                tally.update(dict(marked=int(bool(row['marks'])),div=len(row['lines']),chain=row['series']>=2,
                      heard=row['span']>=2,long=row['span']>=3,pairs=len(row['pairs'])))
            if (k+1)%12==0 or k+1==len(jobs):print(v,tag,mode,k+1,tally,flush=True)
            rows.append(row)
    run.write(out(v,tag,mode),dict(archive=spec['after_sha256'],cases=pan.fp(jobs),rows=rows))
if __name__=='__main__':capture(*sys.argv[1:])

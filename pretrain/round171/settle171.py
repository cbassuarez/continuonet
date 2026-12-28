"""Measure the fate of a distant small grip on the local credited ACoRD archive."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(P/'round022/movement'))
import extract22 as source
import movement22 as move
import numpy as np

LABELS=('breath','full','delayed','light')
OBS=move.OBSERVE
LIMIT=750_000
SEPARATE=move.EARLY
HOLD=35_000
EXTRA=tuple(f'{term}@-{j}' for j in (2,3) for term in ('thin observed','then filled'))
FEATURES=move.FEATURES['recent']+EXTRA

def aligned(data,key):
    scores,events,takes,bass,find=data
    w=key[0]
    raw=takes[key]
    links=bass[key]if key in bass else find(events[w],raw)
    mapping=defaultdict(list)
    for i,j in links:mapping[i].append(j)
    notes=[(m,round(a*1.e6),round((a+d)*1.e6))for m,a,d in raw]
    repeated=Counter((m,a)for m,a,b in notes if b>a)
    score=[];anchors=[]
    for row in scores[w]:
        ix=row['id']
        tone=row['b']
        assert tone==events[w][ix][0]
        score.append(dict(b=tone,d=row['d'],accent=row['accent'],pcs=row['parts'][0]['tones'],
                          connected=row['do']is not None))
        mark=None
        if len(mapping[ix])==1:
            m,a,b=notes[mapping[ix][0]]
            if m==tone and repeated[m,a]==1 and a<b:mark=a
        anchors.append(mark)
    bass_indices={j for _,j in links}
    notes=[n for j,n in enumerate(notes)if j not in bass_indices and n[1]<n[2]]
    return score,anchors,notes

def settling(notes,bass,anchor,end):
    """Longest dwell of any one unambiguous full grip, in a half-open time interval."""
    left=anchor+OBS
    right=min(end-SEPARATE,anchor+LIMIT)
    assert right>left
    contacts=[(m,max(a,left),min(b,right))for m,a,b in notes if m>bass and b>left and a<right]
    marks=sorted({u for _,a,b in contacts for u in (a,b)}|{left,right})
    longest=0
    for a,b in zip(marks,marks[1:]):
        chord=sorted(m for m,x,y in contacts if x<=a<y)
        if 3<=len(chord)<=5 and len(set(chord))==len(chord)and chord[-1]-chord[0]<=16:
            longest=max(longest,b-a)
    return longest,len({m for m,_,_ in contacts})

def after(score,anchors,notes,i,actual):
    if not actual:return 'unsupported'
    if not score[i]['connected']or i+1>=len(score):return 'break'
    a,b=anchors[i:i+2]
    if b is None:return 'anchor'
    if not 240_000<=b-a<=4_000_000:return 'length'
    duration,count=settling(notes,score[i]['b'],a,b)
    return duration,count

def earlier(history,i):
    """At i-1 plus 120 ms the fate of a thin arrival at i-2 is fully observable."""
    return tuple(value for t in (i-2,i-3)for value in history.get(t,(0,0)))

def verify_prefix(score,anchors,notes,i,row):
    cutoff=anchors[i-1]+OBS
    reduced=[(m,a,min(b,cutoff+1))for m,a,b in notes if a<=cutoff]
    prefix=anchors[:i]
    result=list(move.sequence(score[:i+1],prefix,reduced,stop_before=i))
    # Recompute only records whose outcome cannot use a future anchor.
    hist={}
    for t,_,_,actual,_ in result[:-2]:
        if actual and len(actual['after'])<3:
            label=after(score[:i],prefix,reduced,t,actual)
            if not isinstance(label,str):hist[t]=(1,int(label[0]>=HOLD))
    _,x,old,_,_=result[-1]
    assert list(x)+list(earlier(hist,i))==row[0] and old==row[1]

def collect(data,split):
    examples=[];counts=Counter();kinds=Counter();excluded=Counter();by=defaultdict(Counter)
    for key,rows,method in source.observations(data,split):
        score,anchors,notes=aligned(data,key)
        if not examples:
            assert rows==list(move.sequence(score,anchors,notes))
        history={};result=[];tested=False
        for i,x,old,actual,why in rows:
            extra=earlier(history,i)
            y=-1;accent=0
            if actual:
                counts['supported']+=1
                outcome=after(score,anchors,notes,i,actual)
                if not isinstance(outcome,str)and len(actual['after'])<3:
                    history[i]=(1,int(outcome[0]>=HOLD))
                if actual['choice']!='near':
                    counts['far']+=1
                    if isinstance(outcome,str):excluded[outcome]+=1
                    else:
                        longest,number=outcome
                        label=actual['choice']
                        if label=='thin':
                            counts['thin']+=1
                            counts['any']+=int(longest>0)
                            counts['hold70']+=int(longest>=70000)
                            counts['sameDyad']+=int(number==len(actual['after'])==2)
                            label='delayed'if longest>=HOLD else 'light'
                        y=LABELS.index(label)
                        kinds[label]+=1;by[method][label]+=1
                        accent=int(actual['accent'])
                        assert x is not None
            value=list(x)+list(extra)if x is not None else [0.]*len(FEATURES)
            result.append((value,old,y,accent))
            if y>=0 and not tested:
                verify_prefix(score,anchors,notes,i,result[-1])
                counts['prefix']+=1;tested=True
        examples.append((key,result,method))
    n=len(examples);steps=max(len(r)for _,r,_ in examples)
    x=np.zeros((n,steps,len(FEATURES)))
    past=np.zeros((n,steps,len(move.FEEDBACK)))
    y=np.full((n,steps),-1,dtype=int)
    down=np.zeros_like(y,dtype=bool)
    for j,(k,r,src)in enumerate(examples):
        for i,(cur,old,tag,accent)in enumerate(r):
            x[j,i]=cur;past[j,i]=old;y[j,i]=tag;down[j,i]=accent
    works,players,takes=map(np.asarray,zip(*(key for key,_,_ in examples)))
    assert tuple(np.unique(works))==source.SPLIT[split]
    assert len(np.unique(players))==7 and len(examples)==35*len(source.SPLIT[split])
    annotated=np.array([method=='annotated'for _,_,method in examples])
    eligible=y>=0
    counts['silentTakes']=int((~eligible.any(axis=1)).sum())
    counts['downbeats']=int((down&eligible).sum())
    assert int(eligible.sum())==sum(kinds.values())==counts['far']-sum(excluded.values())
    assert counts['thin']==kinds['light']+kinds['delayed']
    weights=np.zeros_like(y,dtype=float)
    for p in np.unique(players):
        active=eligible.any(axis=1)&(players==p)
        present=np.unique(works[active])
        assert len(present)
        for w in present:
            ids=active&(works==w)
            weights[ids]=eligible[ids]/eligible[ids].sum(axis=1,keepdims=True)/ids.sum()/len(present)/7
    assert np.isclose(weights.sum(),1)and np.all((weights>0)==eligible)
    return (dict(x=x,older=past,y=np.maximum(0,y),accent=down,w=weights,
                 work=works,player=players,take=takes,annotated=annotated),
            dict(counts=counts,outcomes=kinds,excluded=excluded,alignment=by))

def checks():
    a=120000;b=1000000
    v=[(63,0,900000),(67,0,900000)]
    assert settling(v,40,0,b)==(0,2)
    for h in (1,34999,35000,70000):
        assert settling(v+[(70,a+10,a+10+h)],40,0,b)==(h,3)
    assert settling(v+[(68,165000,990000)],40,0,240000)==(0,2)
    assert settling(v+[(68,740000,b)],40,0,b)==(10000,3)
    assert settling(v+[(70,130000,200000),(70,130000,200000)],40,0,b)[0]==0
    assert settling(v+[(80,a,400000)],40,0,b)[0]==0
    assert settling(v+[(39,a,400000)],40,0,b)[0]==0

if __name__=='__main__':
    checks()
    data=source.inputs(source.ARCHIVE)
    for split in sys.argv[1:]:
        _,summary=collect(data,split)
        print(split,json.dumps(summary),flush=True)

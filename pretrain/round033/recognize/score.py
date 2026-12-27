"""Blind leave-line-and-seed-out recognition of attacks and releases, without a player import."""
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local/round033/recognize'
MAIN=('chaconne','passacaille')
OTHER=('sicilienne','gigue')
TRIO=MAIN+('sicilienne',)
TESTS={'3/4':(MAIN,TRIO),'6/8':(OTHER,TRIO)}

def dump(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item())

def describe(upper,meter):
    """Only pairs of MIDI ticks are visible. Exclude the closing measure."""
    bar=36
    statement=4*bar
    end=2*statement
    unit={'3/4':12,'6/8':18}[meter]
    pulses=end//unit
    # Half up to 1/12 quarter, clip edges so no closing tonic can enter.
    events=[(min(end-1,(a+40)//80),min(end,(b+40)//80)) for a,b in upper if a<end*80]
    hits={a for a,b in events}
    profile=[{a%unit for a in hits if a//unit==j} for j in range(pulses)]
    start={a for a in hits if a<statement}
    ret={a-statement for a in hits if a>=statement}
    equal,dotted=({0,6},{0,9}) if unit==12 else ({0,6,12},{0,9,12})
    fields=dict(
        strikes=len(events),groups=len(hits),beat=sum(0 in s for s in profile),
        interior=sum(bool(s-{0}) for s in profile),
        halfway=sum(unit//2 in s for s in profile),
        equal=sum(s==equal for s in profile),dotted=sum(s==dotted for s in profile),
        short=sum(2*(b-a)<=unit for a,b in events),
        carry=sum(any(a<t<b for a,b in events) for t in range(unit,end,unit)),
        withdraw=sum(not any(a<t and 4*(t-b)<unit for a,b in events) for t in range(bar,end+1,bar)),
        change=len(ret)-len(start),repeated=len(start&ret)/max(1,len(start|ret)))
    for j in range(bar//unit):
        s=profile[j::bar//unit]
        fields[f'beat{j+1}_entry']=sum(0 in x for x in s)
        fields[f'beat{j+1}_interior']=sum(len(x-{0}) for x in s)
    return fields

def observe(r,meter):
    # The hand labels serve only to extract upper attack and release ticks.
    allnotes=r['notes']
    right=[(a,b,k) for a,b,k,h in allnotes if h==2]
    times=[(a,b) for a,b,k in right]
    return dict(midi=r['midi'],clock=r['tempo'],contacts=allnotes,
                left=[n for n in allnotes if n[3]!=2],right=right,
                body=[n for n in right if n[0]<23040],
                first=[n for n in right if n[0]<11520],
                second=[n for n in right if 11520<=n[0]<23040],
                closing=[n for n in right if n[0]>=23040],
                attacks=[a for a,b,k in right if a<23040],
                lifts=sorted(b for a,b,k in right if a<23040),
                features=describe(times,meter))

def collect(cases,labels,meter):
    valid=[]
    unique=defaultdict(Counter)
    bounds=defaultdict(lambda:defaultdict(list))
    prereqs=Counter()
    for r in cases:
        group=[r['rows'][label] for label in labels]
        if any('declined' in v for v in group):continue
        views=[observe(v,meter) for v in group]
        n={k:len({dump(v[k]) for v in views}) for k in views[0]}
        for k,count in n.items():unique[k][count]+=1
        for key in ('contacts','body','features'):
            bounds[key][r['line']].append(n[key]/len(labels))
        if n['body']>1:
            prereqs['same_clock']+=n['clock']==1
            prereqs['same_left']+=n['left']==1
            prereqs['same_clock_left']+=n['clock']==1 and n['left']==1
        valid.append((r['line'],r['common']['seed'],[v['features'] for v in views]))
    stats=dict(attempted=len(cases),complete=len(valid),unique=unique,body_changes=prereqs)
    if valid:
        stats['ceilings']={k:np.mean([np.mean(v) for v in byline.values()]) for k,byline in bounds.items()}
        stats['changes']={k:len(valid)-v[1] for k,v in unique.items()}
    return valid,stats

def predictions(centroids,spread,x):
    """One unlabeled vector at a time, across all whole-line permutations."""
    distance=(((centroids-x)/spread)**2).sum(axis=-1)
    winners=distance<=distance.min(axis=1,keepdims=True)+1.e-10
    return winners/winners.sum(axis=1,keepdims=True)

def crossfit(rows,labels,swaps,sham=False):
    lines=np.array([line for line,_,_ in rows])
    seeds=np.array([seed for _,seed,_ in rows])
    names=sorted(rows[0][2][0])
    x=np.array([[[v[key] for key in names] for v in vals] for _,_,vals in rows],dtype=float)
    if sham:x[:]=x[:,0:1].copy()
    # The same line swap applies to both keyboards and every seed.
    y=np.broadcast_to(np.arange(len(labels)),(len(swaps),len(rows),len(labels))).copy()
    if len(labels)==2:y^=swaps[:,lines,None]
    byline=defaultdict(list)
    confusion=defaultdict(list)
    audit=[]
    for i,(line,seed,vectors) in enumerate(rows):
        train=np.flatnonzero((lines!=line)&(seeds!=seed))
        assert len(train) and line not in lines[train] and seed not in seeds[train]
        sigma=x[train].std(axis=(0,1))
        sigma[sigma<1.e-10]=np.inf
        centroids=x[train[:,None],y[:,train]].mean(axis=1)
        out=np.stack([predictions(centroids,sigma,v) for v in x[i]],axis=1)
        correct=np.take_along_axis(out,y[:,i,:,None],axis=2).mean(axis=1).ravel()
        byline[line].append(correct)
        confusion[line].append(out[0])
        audit.append(dict(line=line,seed=seed,train=len(train),vectors=vectors,votes=out[0].tolist()))
    scores={line:np.mean(v,axis=0) for line,v in byline.items()}
    avg=np.mean(list(scores.values()),axis=0)
    matrix=np.mean([np.mean(v,axis=0) for v in confusion.values()],axis=0)
    assert np.isclose(np.trace(matrix)/len(labels),avg[0])
    return avg,dict(lines={k:v[0] for k,v in scores.items()},accuracy=avg[0],
                    confusion=matrix.tolist()),audit

def score(cases,labels,ins,meter,nlines):
    data,controls={},{}
    observations=[]
    for k in ins:
        data[k],controls[k]=collect([r for r in cases if r['common']['instrument']==k],labels,meter)
    total=sum(len(rows) for rows in data.values())
    live=sorted({i for rows in data.values() for i,_,_ in rows})
    stats=dict(labels=labels,matched=total,attempted=len(cases),chance=1/len(labels),
               keyboards=controls)
    if any(not rows or any(not any(a!=i and b!=j for a,b,_ in rows) for i,j,_ in rows)
           for rows in data.values()):
        return dict(stats,gate=False,reason='Insufficient complete training folds'),observations
    binary=len(labels)==2
    swaps=np.zeros((2**len(live) if binary else 1,nlines),dtype=int)
    if binary:swaps[:,live]=list(product((0,1),repeat=len(live)))
    scores={}
    for k,rows in data.items():
        scores[k],folds,audit=crossfit(rows,labels,swaps)
        sham=crossfit(rows,labels,swaps[:1],True)[0][0]
        assert np.isclose(sham,1/len(labels))
        assert scores[k][0]<=controls[k]['ceilings']['features']+1e-10
        controls[k].update(**folds,sham=sham)
        observations.append(dict(instrument=k,labels=labels,rows=audit))
    avg=np.mean(list(scores.values()),axis=0)
    stats.update(accuracy=avg[0],changes={field:sum(k['changes'][field] for k in controls.values())
               for field in controls[ins[0]]['changes']},
               ceilings={key:np.mean([k['ceilings'][key] for k in controls.values()])
                         for key in ('contacts','body','features')})
    if binary:
        at_least=int(np.sum(avg>=avg[0]-1.e-10))
        p=at_least/len(swaps)
        gate=all(k['accuracy']>.5 and k['complete']>=.8*k['attempted'] and
                 len(k['lines'])>=6 for k in controls.values()) and avg[0]>=.6 and p<=.05
        stats.update(exact=dict(at_least=at_least,n=len(swaps),p=p,mean=float(avg.mean())),gate=bool(gate))
        assert np.isclose(avg.mean(),.5)
    return stats,observations

def aliases(rows,data):
    counts=defaultdict(Counter)
    copies=0
    for r in rows:
        if not r['checks']:continue
        meter=r['common']['meter']
        copies+=1
        base=r['checks']['unspecified']
        for name,label in data['aliases'][meter].items():
            a=r['checks'][name]
            b=r['rows'][label]
            counts[name]['attempted']+=1
            if 'midi' not in a or 'midi' not in b:
                counts[name]['incomplete']+=1
                continue
            counts[name]['matches_canonical']+=a['midi']==b['midi']
            counts[name]['canonical_differs_generic']+=b['midi']!=base.get('midi')
            counts[name]['matches_generic']+=a['midi']==base.get('midi')
    return dict(repeats=copies,alternatives=counts)

def report(name,pins,rows,data):
    results={}
    failures=[]
    folds={}
    for r in rows:
        for style,v in {**r['rows'],**r['checks']}.items():
            if 'declined' in v:
                failures.append(dict(line=r['line'],clock=r['clock'],seed=r['common']['seed'],
                                  instrument=r['common']['instrument'],meter=r['common']['meter'],
                                  style=style,error=v['declined']))
    for clock in ('fixed','ordinary'):
        for meter,tests in TESTS.items():
            cases=[r for r in rows if r['clock']==clock and r['common']['meter']==meter]
            for labels in tests:
                key=' '.join((clock,meter,*labels))
                stats,folds[key]=score(cases,labels,data['instruments'],meter,len(data['grounds']))
                results[key]=stats
                print(key,stats.get('accuracy'),stats.get('exact'),stats.get('changes'),flush=True)
    path=LOCAL/(name+'-folds.json')
    path.write_text(dump(folds)+'\n')
    pins.update(folds=sha256(path.read_bytes()).hexdigest(),scorer=sha256(Path(__file__).read_bytes()).hexdigest())
    summary=dict(pins=pins,comparisons=results,failures=failures,checks=aliases(rows,data),
                 canonical=sum(len(r['rows']) for r in rows),
                 controls=sum(len(r['checks'])+bool(r['checks']) for r in rows))
    path=HERE/(name+'.json')
    path.write_text(json.dumps(json.loads(dump(summary)),indent=1)+'\n')
    print(path,summary['canonical'],summary['controls'],len(failures),'declines')

"""Independent interval and release audit in ticks and elapsed time, after the native join cut."""
from pathlib import Path
from collections import Counter
from bisect import bisect_right
from functools import lru_cache
import sys,json,gzip,hashlib
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
from capture import L,STUDY,SEALED,inputs,PANELS,digest


def read(panel,v):
    path=L/f'{panel}-{v}.json.gz'
    return json.loads(gzip.decompress(path.read_bytes()))


def clock(d):
    t=[x for x,y in d['tempo']]
    u=[y for x,y in d['tempo']]
    assert t and t[0]==0
    cash=[0]
    for a,b,k in zip(t,t[1:],u):cash.append(cash[-1]+(b-a)*k)
    @lru_cache(None)
    def ms(tick):
        j=bisect_right(t,tick)-1
        return (cash[j]+(tick-t[j])*u[j])/960000
    return ms


def note_windows(d,s,ms):
    at=round(s['t']*960);end=round((s['t']+s['d'])*960)
    contacts=[(a,b,m)for a,b,m,h,f in d['hand']if a<end and at<b and h==2]
    ticks=sorted({at,end}|{t for a,b,m in contacts for t in (a,b)if at<t<end})
    lengths=Counter();run=peak=0
    third=s['degrees'].get('3')
    for x,y in zip(ticks,ticks[1:]):
        tones={m%12 for a,b,m in contacts if a<=x<b}
        fifth=(s['b']+7)%12 in tones
        sixth=any((s['b']+k)%12 in tones for k in (8,9))
        dt=ms(y)-ms(x)
        run=run+dt if sixth and not fifth else 0
        peak=max(peak,run)
        for key,condition in [('third',third in tones),('fifth',fifth),('sixth',sixth),
                              ('sixthOnly',sixth and not fifth),('fifthOnly',fifth and not sixth),
                              ('overlap',fifth and sixth),('noUpper',not tones)]:
            if condition:lengths[key]+=dt
    declared={m%12 for m in s['voicing']}
    positive=(set(s['must'])<= {m%12 for a,b,m in contacts})
    return dict(**{k:round(lengths[k],4)for k in ('third','fifth','sixth','sixthOnly','fifthOnly','overlap','noUpper')},
        duration=round(ms(end)-ms(at),4),longestSixthOnly=round(peak,4),literalHit=positive,
        fifthInGrip=(s['b']+7)%12 in declared,
        sixthInGrip=any((s['b']+k)%12 in declared for k in (8,9)),grip=s['voicing'],slot=s['event'],
        role=s['role'],text=s['text'],count=len(contacts),wrong=set(s['pcs'])!=declared and not declared.issubset(s['pcs']))


def prepared(d):
    rows=[]
    for i in range(1,len(d['slots'])-1):
        prior,s,n=d['slots'][i-1:i+2]
        pc=s['degrees'].get('4');q=n['degrees'].get('3')
        if pc is None or q is None or '4'in n['degrees']or (pc-q)%12 not in (1,2)or(s['b']-n['b'])%12:continue
        allowed=set(prior['pcs'])|{prior['b']%12}
        if prior['role']in ('53','_','7')and '3' not in prior['text']and '3'in prior['degrees']:
            allowed.update((prior['b']+k)%12 for k in (3,4))
        required=pc in allowed
        at=round(s['t']*960);res=round(n['t']*960)
        keys=d['hand']
        kept=[m for a,b,m,h,f in keys if h==2 and m%12==pc and a<at and b==res]
        attacked=any(h==2 and m%12==pc and at<=a<res for a,b,m,h,f in keys)
        moved=any(h==2 and a==res and m%12==q and x-m in (1,2)for x in kept for a,b,m,h,f in keys)
        dyad=len(set(s['voicing']))<3
        contact=any(h==2 and m%12==s['degrees'].get('5') and a<res<b for a,b,m,h,f in keys)
        rows.append(dict(i=i,required=required,bound=bool(kept),moved=moved,reattacked=attacked,dyad=dyad,
            fifthKept=contact,verified=len(kept)==1 and moved and not attacked and (not dyad or contact)))
    return rows


def release(a,b):
    out=Counter()
    ma=clock(a);mb=clock(b)
    def notes(row):return {(t,m,h):(u,f)for t,u,m,h,f in row['hand']}
    x=notes(a);y=notes(b)
    assert len(x)==len(a['hand']) and len(y)==len(b['hand'])
    for t,m,h in x.keys()|y.keys():
        k=t,m,h
        side='R'if h==2 else 'L'
        if k not in x:out[side+'_added']+=1;continue
        if k not in y:out[side+'_removed']+=1;continue
        out[side+'_sameStart']+=1
        u,f=x[k];v,g=y[k]
        if f!=g:out[side+'_finger']+=1
        if u!=v:
            out[side+'_offset']+=1
            out[side+('_earlier'if v<u else '_later')]+=1
        if u==v and abs(mb(v)-ma(u))>.001:out[side+'_clockOnlyAtEnd']+=1
        delta=mb(v)-mb(t)-(ma(u)-ma(t))
        if abs(delta)>.001:out[side+'_elapsedChange']+=1
    return dict(out)


def summary(data):
    totals=Counter()
    fourths=[]
    for d in data:
        totals['requests']+=1
        if 'error'in d:totals['refused']+=1;continue
        assert d['seed']==d['requested']==d['accepted']
        totals['ok']+=1
        totals['proofFailures']+=int(any(d['proof']))
        totals['explicitHits']+=d['hits']
        totals['wrong']+=len(d['issues'])
        totals['protectedSevenths']+=d['protected']
        totals['upperHolds']+=len(d['holds'])
        totals['contacts']+=len(d['hand'])
        totals['upper']+=sum(h==2 for a,b,m,h,f in d['hand'])
        totals['doubled']+=d['registered']
        totals['continuations']+=int(d['keep']is not None)
        totals['unverifiedBeforeNativeJoin']+=int(d['rawCutNeededSolve'])
        for s in d['slots']:
            if s['role']=='_'and (s['b']-d['lead'])%12 in (3,4) and s['degrees'].get('5')==(s['b']+7)%12:
                w=note_windows(d,s,clock(d))
                totals['plainHosts']+=1
                totals['sixInGrip']+=w['sixthInGrip']
                totals['halfSixthOnly']+=w['sixthOnly']*2>=w['duration']
                totals['noSoundingFifth']+=w['fifth']==0
                totals['noStructuralFifth']+=not w['fifthInGrip']
                totals['fifthMs']+=w['fifth'];totals['sixthOnlyMs']+=w['sixthOnly']
        for q in prepared(d):
            totals['fourths']+=1
            if not q['required']:continue
            totals['preparedForms']+=1
            totals['fourthsHeld']+=q['verified']
            totals['reduced']+=q['dyad']
            if not q['verified']:fourths.append([d['id'],q])
    return dict(counts={k:round(v,3)for k,v in totals.items()},fourthExceptions=fourths,
        failed=[dict(id=d['id'],seed=d['requested'],reason=d['error'][:130])for d in data if 'error'in d],
        maxClockErrorSeconds=max(d['discrepancy']for d in data if 'discrepancy'in d))


def observed(panel,arm):
    compared=[]
    if panel not in ('controls','fresh','dev'):return {}
    baseline=json.loads((L.parent/f'{panel}-167-{arm}.json').read_bytes())
    return {r['id']:r for r in baseline}


def diff(panel):
    a=read(panel,167);b=read(panel,172)
    previous=observed(panel,'base');solo=observed(panel,'staged')
    totals=Counter();timing=Counter()
    actual={};changes=[];lost=[];gained=[];coverage=[]
    for x,y,(name,c,i) in zip(a,b,inputs(panel),strict=True):
        assert x['id']==y['id']==name and x['request']==y['request']==digest(c)
        if 'error'in y or 'error'in x:
            if 'error'not in x:lost.append(name)
            if 'error'not in y:gained.append(name)
            continue
        if previous:
            assert previous[name]['midi']==x['midi'] and previous[name]['hands']==x['fingers']
            totals['newVsIsolatedMidi']+=int(solo[name]['midi']!=y['midi'])
            totals['newVsIsolatedHands']+=int(solo[name]['hands']!=y['fingers'])
            totals['newVsIsolatedGrip']+=int(solo[name]['guide'][:len(y['slots'])]!=[s['voicing']for s in y['slots']])
        for k in ('midi','audible','guides','written','route','pickup','rank','holds','tempo','last','owed','contacts','fingers'):
            totals[k]+=x[k]!=y[k]
        totals['unaffectedAudible']+=not x['issues']and x['audible']!=y['audible']
        totals['changedWrong']+=bool(x['issues'])and x['audible']!=y['audible']
        delta=release(x,y)
        timing.update(delta)
        if x['midi']!=y['midi']:
            changes.append(dict(name=name,seed=x['seed'],fault=x['issues'],release=delta,
                              isolated=None if not solo else solo[name]['midi']==y['midi']))
        if panel in ('fresh','controls','matched','dev'):
            item=[]
            for d in (x,y):
                spans=[note_windows(d,s,clock(d))for s in d['slots']if s['event']==i]
                item.append(spans)
            actual[name]=item
            for u,v in zip(*item,strict=True):
                if u!=v:totals['changedHostSlots']+=1
                if not v['literalHit']:coverage.append((name,v))
    (L/f'{panel}-change.json').write_text(json.dumps(dict(cases=changes,intervals=actual),indent=1))
    return dict(R167=summary(a),R172=summary(b),changed=dict(totals),motion=dict(timing),
                losses=lost,recovered=gained,missingRequested=coverage,inputs=digest(list(inputs(panel))),
                sources={v:hashlib.sha256((L/f'{panel}-{v}.json.gz').read_bytes()).hexdigest()for v in SEALED})


def detail():
    nominal=json.loads((L/'controls-change.json').read_bytes())['intervals']
    matched=json.loads((L/'matched-change.json').read_bytes())['intervals']
    evidence={}
    for label,source,suffix in (('53',nominal,'-53'),('6',nominal,'-6'),('63',nominal,'-63'),('sameSeed6',matched,'-6S')):
        out={}
        for idx,v in enumerate(('R167','R172')):
            selected=[a[idx][0]for name,a in source.items()if name.partition('-')[2]==suffix[1:]]
            assert len(selected)==16 and all(x['role']==('53'if label=='53'else'6')for x in selected)
            fields=['fifthInGrip','sixthInGrip','literalHit']
            sample=dict(n=len(selected),**{field:sum(s[field]for s in selected)for field in fields})
            for name in ('third','fifth','sixth','sixthOnly'):
                sample[name]=dict(nonzero=sum(k[name]>0 for k in selected),
                    overHalf=sum(k[name]*2>=k['duration']for k in selected),totalMs=round(sum(k[name]for k in selected),3))
            out[v]=sample
        evidence[label]=out
    return evidence


def main(names):
    data={k:diff(k)for k in names}
    if 'matched'in data and 'controls'in data:data['figures']=detail()
    data['parents']=SEALED
    (D/'results.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for k in names:
        x=data[k]
        print(k,x['R172']['counts'],x['changed'],x['losses'],len(x['missingRequested']))

if __name__=='__main__':main(sys.argv[1:]or PANELS)

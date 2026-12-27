"""Recover what a second and third finger did, including contact and travel before the next attack."""
from pathlib import Path
from collections import Counter
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import capture65 as cap
from motion.audit import clock
from capture65 import pan,get,earlier,cells
def closed(x):
    return [round(v,4)for v in np.percentile(x,[0,25,50,75,100])]if x else []
def trace(version,panel):
    out={}
    warnings={}
    for r in get(version,panel):
        name=str(r['i'])+'-'+r['arm']
        if r.get('issues'):
            assert r['issues']==['motion']
            warnings[name]=r['raw']
        tr=r['trace'].get('roll')
        if not tr:continue
        hands=r['rows']
        right=[q for q in hands if q['track']==2]
        ms=clock(r)
        notes=pan.keys(hands)
        times=[];leads=[];groups=[];report=[]
        for s,f in cells(r):
            for j,(t,m)in enumerate(zip(f['times'],f['pitches'],strict=True)):
                simultaneous=sorted([q for q in right if q['tick']==t],key=lambda q:q['pitch'])
                assert all(n['hand']=='R' for n in simultaneous)
                pitches=[n['pitch']for n in simultaneous]
                fingers=[n['finger']for n in simultaneous]
                size=len(simultaneous)
                assert size==len(set(fingers)) and m in pitches
                if not j and size>1:
                    assert version=='065' and f['entry65'] and not f['incoming']
                    assert f['pitches'][1] not in pitches
                    a=round(960*s['t'])
                    bass,=[(x,y)for x,y,k,h in notes if x==a and k==s['b'] and h==0]
                    last=max(n['end']for n in right if n['tick']<t)
                    release=ms(last,t)
                    after=f['times'][1]
                    # All fingers from this stroke, and the bass, must be down together.
                    off=min(n['end']for n in simultaneous)
                    hold=ms(t,min(off,bass[1]))
                    assert hold>=32 and release>=0
                    assert len(set(p%12 for p in pitches))==size
                    report.append(dict(time=t,pitches=pitches,fingers=fingers,hold=hold,arrival=ms(a,t),
                                       rise=release,tail=ms(after,off),slot=s['event'],at=ms(0,t),nextGap=ms(t,after),
                                       after=f['pitches'][1],before=leads[-1],lead=m))
                times.append(t);leads.append(m);groups.append(pitches)
        for q in report:
            n=times.index(q['time'])
            q['joinedBefore']=sum(len(a)>1 for a in groups[max(0,n-8):n])
            q['joinedAfter']=sum(len(a)>1 for a in groups[n+1:n+9])
        out[name]=(r,report,times,groups)
    return out,warnings
def run():
    seal=earlier.init('065')
    allrows={}
    observed=[]
    stats=Counter()
    for panel in cap.keys:
        old,w1=trace('064',panel)
        new,w2=trace('065',panel)
        assert old.keys()==new.keys()and w1==w2
        rows={}
        for k,(b,contacts,ts,gs) in new.items():
            a,_,prev,old_groups=old[k]
            info=b['trace']['roll']
            if not contacts and a['raw']!=b['raw']:
                stats['changedElsewhere']+=1
            stats['changedMidi']+=b['raw']!=a['raw']
            stats['timingTicks']+=ts!=prev
            stats['tempo']+=a['tempo']!=b['tempo']
            if 'limit65'in info:
                stats['reduced']+=1
                for event,maximum in info['limit65']:
                    s,f=next((s,f)for s,f in cells(b)if s['event']==event)
                    assert 1+sum(t==f['times'][0]for t,_ in f['extra62'])<=maximum
                stats['recovered']+=a['raw']==b['raw']
            if contacts:
                stats['touched']+=1
                stats['both']+=len(contacts)>1
                stats['crossing']+=bool(info.get('bridge'))
                stats['ending']+=bool(b['trace'].get('ending'))
                n=sum(len(gs[i])>1 for i in range(len(gs)))
                m=sum(len(g)>1 for g in old_groups)
                stats['otherChange']+=n-m-len(contacts)
                stats['alsoMore']+=n>m+len(contacts)
                stats['alsoLess']+=n<m+len(contacts)
                for c in contacts:
                    observed.append(c)
                    stats['keys'+str(len(c['pitches']))]+=1
                    stats['overlap']+=c['tail']>0
                    stats['lift']+=c['rise']>=30
                    stats['answer']+=c['joinedAfter']>0
            if contacts or 'limit65'in info or a['raw']!=b['raw']:
                rows[k]=dict(before=a['raw'],midi=b['raw'],contacts=contacts,limits=info.get('limit65'),
                        joinedBefore=sum(len(g)>1 for g in old_groups),joinedNow=sum(len(g)>1 for g in gs))
        allrows[panel]=dict(warnings=w1,rows=rows)
    metrics={k:closed([r[k]for r in observed])for k in ['rise','arrival','nextGap','hold','tail','joinedBefore','joinedAfter']}
    print(stats,metrics)
    result=dict(archive=seal['after_sha256'],summary=stats,metrics=metrics,panels=allrows)
    (D/'strokes.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':run()

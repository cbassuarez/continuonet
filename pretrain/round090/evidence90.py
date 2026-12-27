"""Count independent attacks, durations, carries and steps from verified contacts."""
from pathlib import Path
from collections import Counter
import sys
PRE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(PRE/('round'+s))for s in ('080','082','083')]
from sound83 import third
from heard82 import window

def elapsed(changes):
    assert changes[0][0]==0 and all(t<x and v>0 for (t,v),(x,u)in zip(changes,changes[1:]))
    def ms(a,b):
        return round(sum(max(min(b,w)-max(a,t),0)*v for (t,v),w in zip(
            changes,[t for t,_ in changes[1:]]+[b],strict=True))/960000,4)
    return ms

def carry(p,job):
    """One opportunity per real held key per crossing. Multiple returns count once."""
    rows=p['hands']
    ms=elapsed(p['clock'])
    right=sorted((r['tick'],r['end'],r['pitch'],r['finger'])for r in rows if r['track']==2)
    bass={r['tick']:r['pitch']for r in rows if r['track']==0}
    size=int(960*job['length'])
    offered=[]
    for j,slot in enumerate(p['segments']):
        a,b=slot['on'],slot['end']
        if not j:continue
        proposal=slot.get('continuation86')
        found=0
        for x,u,m,f in right:
            if not x<a<u:continue
            row=dict(slot=j,at=a,bass=a in bass,bar=a%size==0,pitch=m,start=x,end=u,
                finger=f,beforeMs=ms(x,a),afterMs=ms(a,u))
            row['changes']=a in bass and bass[max(t for t in bass if t<a)]!=bass[a]
            row['where']='bar'if row['bar']else'next'if row['bass']else'inside'
            row['phase']=next((k for t in p['sites']for k,v in (
                 ('prepare',t['i']),('arrive',t['i']+1))if v==j),'other')
            attacks=[(l,v,g)for l,v,n,g in right if n==m and a<l<b]
            row['back']=[]
            last,lift=x,u
            for l,v,g in attacks:
                between=[n for s,z,n,_ in right if lift<=s<l and n!=m and abs(m-n)<=7]
                attack,gap=ms(last,l),ms(lift,l)
                assert attack>=145 and gap>=48
                row['back'].append(dict(at=l,end=v,finger=g,attackMs=attack,gapMs=gap,between=between))
                last,lift=l,v
            if proposal and m==proposal['pitch']:
                found+=1
                assert attacks and len(attacks)==len(proposal['returns'])
                row['planned']=proposal
                row['retimed']=[x,u]+[s for s,_,_ in attacks]!=[proposal['onset'],proposal['lift']]+proposal['returns']
            offered.append(row)
        assert found==int(bool(proposal)),(job['id'],slot,found)
    return offered

def contact(t,p):
    """Cross-check the plan against exact bass, resolution and simultaneous support."""
    x,a,b=t['onset'],t['join'],t['end']
    root=t['root']
    ms=elapsed(p['clock'])
    assert t['ring']==ms(a,b)and t['duration']==ms(x,a)
    assert root+1==t['prior']and not t['forced']
    right=[(r['tick'],r['end'],r['pitch'])for r in p['hands']if r['track']==2]
    bass=[(r['tick'],r['end'],r['pitch'])for r in p['hands']if r['track']==0]
    assert any(l==x and m==root+1 for l,u,m in bass)
    hits=[m for l,u,m in right if u>x and l<a and (m-root)%12==1]
    assert sorted(hits)==sorted(t['hits'])
    step=[m for l,u,m in right if u==a and (m-root)%12==10 and
         any(s==a and n==m+2 for s,f,n in right)]
    assert sorted(step)==sorted(m for m,n in t['directed']if n==m+2)
    spans=[]
    ticks=sorted({x,a}|{t for l,u,n in bass+right for t in (l,u)if x<t<a})
    for l,u in zip(ticks,ticks[1:]):
        keys={(m-root)%12 for start,stop,m in right if start<=l<stop}
        if {5,10}<=keys and any(start<=l<stop and m==root+1 for start,stop,m in bass):
            if spans and spans[-1][1]==l:spans[-1][1]=u
            else:spans.append([l,u])
    support=max([ms(l,u)for l,u in spans]+[0])
    assert support==t['maxJoint'],(t,support)
    evidence=third(t,p['hands'])
    assert (evidence['strict'],evidence['mixed'],evidence['bass'])==(t['early'],t['wrong'],t['attacked'])
    heard=evidence['strict']or evidence['ornament']
    joint=support>=min(.2*t['duration'],80)-.001
    resolved=not hits and bool(step)and joint and t['attacked']and heard and not t['wrong']
    values=Counter(sites=1,octave=bool(hits),step=bool(step),support=joint,bass=t['attacked'],
              snapshot=t['early'],wrong=t['wrong'],heard=heard,full=resolved,
              neighborOutsideSnapshot=not evidence['strict']and evidence['ornament'])
    for k,l,u,mskey in [('before',x,a,'duration'),('after',a,b,'ring')]:
        values.update({k+'.'+name:int(v)for name,v in window(p,l,u,t[mskey],t[k]).items()})
    return values,evidence

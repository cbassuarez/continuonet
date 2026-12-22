"""Checks the sounded pitches. The reference in this file was read directly
from Schulenberg's Exercises page 6, independently of the input parser."""
import keyaudit,json
from pathlib import Path

# Each row gives MIDI bass, third, and fifth or sixth as pitch classes.
# Mark a figured sixth explicitly, never infer it from the generated voices.
A=[(48,3,7,0),(46,2,7,1),(44,0,5,1),(43,11,2,0),
   (44,0,3,0),(43,10,3,1),(41,8,2,1),(39,7,10,0)]
B=[(58,2,7,1),(56,0,5,1),(55,10,3,1),(53,8,2,1),
   (51,7,0,1),(50,5,11,1),(51,7,0,1),(53,9,2,1),
   (55,11,2,0),(48,3,7,0),(50,5,11,1),(51,7,0,1),
   (53,8,2,1),(55,11,2,0),(43,11,2,0),(48,3,7,0)]
SCORE=A*2+B*2
DUR=([2,2,2,6]*4)+([2]*15+[6])*2
def fraction(ns,t,u,pcs):
    notes=[(max(t,x),min(u,y),p)for x,y,p,h in ns if h==2 and x<u and y>t]
    cuts=sorted({t,u}|{x for x,y,p in notes}|{y for x,y,p in notes})
    return sum(b-a for a,b in zip(cuts,cuts[1:]) if pcs<={m%12 for x,y,m in notes if x<=a and y>=b})/(u-t)
def inspect(ns,q):
    t=0;report=[];bass=[];alert=[]
    for j,((b,c,d,is6),dur) in enumerate(zip(SCORE,DUR,strict=True)):
        end=t+dur*q
        bass.append((t,b))
        coverage=fraction(ns,t,end,{d})
        joint=fraction(ns,t,end,{c,d})
        if is6 and (coverage<.20 or joint<.20):alert.append([j,'weak sixth',coverage,joint])
        if j in (15,31,47) and joint<.2:alert.append([j,'tonic',joint])
        report.append(dict(slot=j,bass=b,sixth=bool(is6),required=round(coverage,5),joint=round(joint,5)))
        t=end
    actual=sorted((x,m)for x,y,m,h in ns if h==0)
    if actual!=bass:alert.append(['bass mismatch'])
    # A key or its octave must physically make the final B-natural to C.
    for j in (31,47):
        boundary=sum(DUR[:j])*q
        arrival=any(h==2 and m%12==11 and y==boundary and any(h2==2 and x2==boundary and m2==m+1
             for x2,y2,m2,h2 in ns)for x,y,m,h in ns)
        if not arrival:alert.append([j,'missing B to C'])
    active=[r for r in report if r['sixth']]
    return dict(attacks=len(actual),sixths=len(active),min_sixth=min(r['required']for r in active),
          min_joint=min(r['joint']for r in active),mean_joint=sum(r['joint']for r in active)/len(active),
          alerts=alert,records=report)
def verify(data):
    ns,tm,q=keyaudit.decode(data);result=inspect(ns,q)
    assert result['alerts']==[],result['alerts']
    # Remove all matching notes intersecting the second harmony, including carries.
    wrong=[note for note in ns if not(note[3]==2 and note[2]%12==7 and note[0]<q*4 and note[1]>q*2)]
    assert any(a[:2]==[1,'weak sixth']for a in inspect(wrong,q)['alerts'])
    wrong=[k for k in ns if k[3]!=0 or k[0]!=0]
    assert ['bass mismatch']in inspect(wrong,q)['alerts']
    wrong=[n for n in ns if not(n[3]==2 and n[2]%12==11 and n[1]==114*q)]
    assert [47,'missing B to C'] in inspect(wrong,q)['alerts']
    result['negative_controls']=3
    return result

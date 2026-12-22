"""Conditional voicing model for entering, carrying and leaving 6/3 chords.
A role vector may contain two equal pitches. The keyboard plays a single key."""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
import pitch

AXES=('closed third sixth unison unison_high previous_unison chain_unison chain_third chain_bass '
      'same_doubling bass_third third_bass bass_sixth sixth_bass third_sixth sixth_third '
      'third_above sixth_above chain_third_above chain_sixth_above '
      'tritone_bass tritone_third tritone_sixth keep step leap '
      'top_hold top_step top_leap top_sixths outer_contrary parallel_motion '
      'stretch octave_drop decline rise high low crowd reach '
      'halfstep_doubled shared_double close_previous_changed root_arrival').split()
def part(b,m):
    n=(m-b)%12
    return 0 if n==0 else 1 if n in (3,4) else 2 if n in (8,9) else 3
def doubled(b,v):
    used=[0]+[part(b,p)for p in v]
    return next((x for x in range(3)if used.count(x)>1),-1)
def eligible(s):
    return (s.role=='6' and 3 in s.degrees and 6 in s.degrees and
            (s.degrees[3]-s.b)%12 in (3,4) and (s.degrees[6]-s.b)%12 in (8,9))
def unisons(s,choices):
    if not eligible(s) or not set(s.must)<={s.degrees[3],s.degrees[6]}:return choices
    keys=[m for m in range(max(49,s.b+1),85) if m%12 in (s.degrees[3],s.degrees[6])]
    extra=[]
    for a in keys:
        for b in keys:
            if a<b<=a+8 and a%12!=b%12:extra.extend(((a,a,b),(a,b,b)))
    return tuple(choices)+tuple(extra)
def features(a,b,u,v):
    p,q=a[0],b[0];before=a[1]=='6';after=b[1]=='6';pair=before and after
    old=doubled(p,u) if before else -1;now=doubled(q,v) if after else -1
    same=len(set(v))==2
    uu=len(set(u))==2
    z=[y-x for x,y in zip(u,v)];d=q-p;lead=z[-1];top=part(q,v[-1]) if after else -1
    tr=after and {3,9} <= {(m-q)%12 for m in v}
    changes=sum(abs(m) in (1,2)for m in z);full=now==0
    return (full,now==1,now==2,same,v[1]==v[2],uu and same,pair and same,pair and now==1,pair and now==0,
        pair and old==now,old==0 and now==1,old==1 and now==0,old==0 and now==2,old==2 and now==0,
        old==1 and now==2,old==2 and now==1,top==1,top==2,pair and top==1,pair and top==2,
        tr and full,tr and now==1,tr and now==2,z.count(0),changes,sum(abs(m)>4 for m in z),
        lead==0,abs(lead)in(1,2),abs(lead)>4,pair and part(p,u[-1])==top==2,lead*d<0,
        sum(x*d>0 for x in z),abs(v[-1]-v[0]-u[-1]+u[0])/6,v[0]-u[0]<-6,
        after and d<0 and full,after and d>0 and full,max(0,v[-1]-76)/6,max(0,66-v[-1])/6,
        max(0,9-(v[0]-q))/6,max(map(abs,z))/6,abs(d)==1 and full,
        after and any(m in u and part(q,m)==now for m in v),pair and old==0 and now!=0,
        not after and before and (v[-1]-q)%12==0)
@lru_cache(None)
def weights():
    m=json.load(open('models/sixth19.json'))
    assert m['axes']==AXES
    return np.array(m['weights'])
@lru_cache(24000)
def posterior(a,b,u,vs):
    base=np.asarray(list(pitch.load().distribution(a,b,u,vs).values()))
    z=np.array([features(a,b,u,v)for v in vs],float)@weights()-base
    z-=z.max()
    return tuple(math.log(sum(np.exp(z)))-z)
def costs(a,b,u,vs):
    return dict(zip(vs,posterior(pitch.compact(a),pitch.compact(b),u,tuple(vs))))

def mark(sl,mode):
    """Invoke the extension only on connected 6/3 chains. The model has
    no exercise identifiers or access to reference upper notes."""
    ids=set()
    for i,(a,b)in enumerate(zip(sl,sl[1:])):
        if eligible(a) and eligible(b) and abs(a.b-b.b)in (1,2):ids.update([i,i+1])
    for i in sorted(ids):
        s=sl[i];s.sixth19=mode
        s.sensitive19=set()
        # Above a tritone, the raised note tends up to the next harmony.
        # Include the inverted tendency of a descending semitone bass.
        if i+1<len(sl):
            dest=sl[i+1]
            if s.b-dest.b==1:s.sensitive19.add(s.b%12)
            if (s.degrees[6]-s.degrees[3])%12==6 and (s.degrees[6]+1)%12 in dest.pcs:
                s.sensitive19.add(s.degrees[6])
            if dest.b-s.b==1 and (s.degrees[3]-s.b)%12==3:s.sensitive19.add(s.b%12)
    return sorted(ids)
def transition(a,b,u,v):
    cost=0.
    if getattr(b,'sixth19',None):
        degree=doubled(b.b,v)
        if (b.b%12,b.degrees[3],b.degrees[6])[degree] in b.sensitive19:cost+=6.
        if getattr(a,'sixth19',None):
            if doubled(a.b,u)==degree:cost+=23.
            if len(set(u))<3 and len(set(v))<3:cost+=3.
            # Pitch classes in the scale plus written accidentals.
            spell=lambda s:{x:'CDEFGAB'[(('CDEFGAB'.index(s.bass[0])+n-1)%7)]for n,x in s.degrees.items()}
            old=spell(a);new=spell(b)
            for m,n in zip(u,v):
                if abs(m-n)!=3:continue
                letters='CDEFGAB'
                if (letters.index(new[n%12])-letters.index(old[m%12]))%7 in (1,6):cost+=3.
    return cost

def overlap(player,i):
    """Measure actual simultaneous third and sixth, including a carried
    key. A doubled voice adds no duration to the interval union."""
    s=player.env.sl[i];a,b=player.a,player.b
    target={s.degrees[3],s.degrees[6]}
    events=sorted((max(a,n['a']),min(b,n['u']),n['m']%12)
        for n in player.held+player.kb.notes[player.initial:]
        if n['hand']=='R' and n['m']%12 in target and n['a']<b and n['u']>a)
    times=sorted(set(t for on,off,_ in events for t in (on,off)))
    total=0
    for x,y in zip(times,times[1:]):
        if {p for on,off,p in events if on<=x and off>=y}==target:total+=y-x
    return total/(b-a)

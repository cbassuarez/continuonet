"""Masked gesture costs. Only selected attacks and their score clocks enter the model."""
from math import exp, sqrt
from itertools import groupby
from collections import defaultdict
from statistics import mean
from hashlib import sha256
import json

AXES=('regular','tight','pulse','triple','flat','turn','octave','arrive','register','spread','density','rush')
UNIT=960000000
def bound(x):return max(0.,min(1.,x))
def cv(g):
    m=sum(g)/len(g)
    return sqrt(sum((x-m)**2 for x in g)/len(g))/m if m>0 else 0.

def vector(p,ids):
    # One tuple per permitted action, never all sounding keys in its time range.
    rows=[]
    for k in ids:
        n=p['actions'][k]
        s=p['structure'][n['i']]
        rows.append((round(n['on']*960),round(n['end']*960),n['m'],n['kind'],n['hand'],n['i'],
                     round(s['t']*960),round(s['d']*960),int(p['trajectory'][n['event']]['mpb'])))
    return rows

def family(rows):
    groups=defaultdict(list)
    for i,n in enumerate(rows):
        if n[4]=='R':groups[n[5],n[3]].append(i)
    for (slot,name),indices in groups.items():
        indices=sorted(indices,key=lambda j:rows[j][0])
        if len(indices)<2:continue
        if name.startswith(('diminution-','voice-')) or name in ('strand','practice','tremolo'):
            yield name,indices

def alternating(keys):
    return (len(keys)>=3 and 0<abs(keys[1]-keys[0])<=2 and
            all(a==b for a,b in zip(keys[2:],keys)))

def features(rows):
    value=dict.fromkeys(AXES,0.)
    def put(key,x):value[key]=max(value[key],bound(x))
    for name,idx in family(rows):
        seq=[rows[j] for j in idx]
        start,d,mpb=seq[0][6:]; scale=mpb/UNIT
        ts=[n[0] for n in seq]; keys=[n[2] for n in seq]
        gaps=[(b-a)*scale for a,b in zip(ts,ts[1:])]
        if min(gaps)<.04:continue
        if alternating(keys):
            if len(keys)>=4:put('regular',1-cv(gaps)/.23)
            else:put('tight',(sum(gaps)-.195)/.15)
        elif len(ts)>=4:
            # Off-grid deviations in straightforward duple divisions. Longer
            # ornamental cells also have their own pacing and contour features.
            unit=120 if min(b-a for a,b in zip(ts,ts[1:]))<200 else 240
            put('pulse',mean(abs((a-start)/unit-round((a-start)/unit))*2 for a in ts[1:]))
            put('flat',1-cv(gaps)/.33)
            put('turn',sum((q-m)*(m-l)<0 for l,m,q in zip(keys,keys[1:],keys[2:]))/(len(keys)-2))
            put('rush',1-(ts[0]-start)/d)
        if len(ts)>=3:
            put('arrive',max(0,(start+d-seq[-1][1])*scale-.022)/.25)
            if any(n[5]==seq[-1][5]+1 for n in rows) and seq[-1][1]>=start+d:
                # If a selected approach binds a common note into the next
                # selected chord, measure how much room it gets before arrival.
                put('arrive',(ts[-1]-start-d*.60)/(.4*d))
    for slot,group in groupby(sorted(rows,key=lambda a:(a[5],a[0])),key=lambda a:a[5]):
        notes=list(group)
        start,d,mpb=notes[0][6:];scale=mpb/UNIT
        ups=[x for x in notes if x[4]=='R']
        repeats=sorted(set(n[0]-start for n in ups if n[3]=='place' and n[0]-start>.18*d))
        if d in (2880,5760) and len(repeats)>=3:
            put('triple',mean(min(abs(a/d-f) for f in (1/3,2/3,5/6)) for a in repeats)*10)
        if ups:
            put('density',1-len(ups)/max(1,d/240))
            for a in ups:
                for b in notes:
                    if b[4]=='L' and a[2]-b[2] in (12,24,36):
                        put('octave',1-abs(a[0]-b[0])*scale/.108)
                    if b[4]=='R' and b[0]<a[1] and a[0]<b[1]:
                        put('spread',(abs(b[2]-a[2])-8)/6)
    # Only neighboring lassoed contacts can provide evidence of a missed octave.
    for n in rows:
        if n[4]!='R':continue
        tail=[m for m in rows if m[4]=='R' and m[5]==n[5]+1]
        if tail and any(abs(n[2]-m[2]) in (10,11,13,14) for m in tail) and not any(abs(n[2]-m[2])<=2 for m in tail):
            put('register',1)
    return [value[k] for k in AXES]


def stamp(p):
    # Whitelist a whole verified original, including contact identities, before
    # using its sparse support. An unmatched reading always has zero bias.
    addresses=[(n['i'],n['kind'],n['hand'],n['m'],round(n['on']*960),round(n['end']*960)) for n in p['actions']]
    return sha256(json.dumps([p['instrument'],p['round024']['sha256'],addresses],separators=(',',':')).encode()).hexdigest()

def paced(rows,seq,on,*,delay=False):
    # Move only selected attacks. Keep each breath gap and the sounding exit.
    result=list(rows)
    for l,j in enumerate(seq):
        n=rows[j];a,b=n[:2]
        if l+1<len(seq):
            gap=rows[seq[l+1]][0]-b
            if gap<0:return
            b=on[l+1]-gap
        u=on[l]
        if u<n[6] or u>=n[6]+n[7] or (b-u)*n[8]/UNIT<.036:return
        if l and (u-on[l-1])*n[8]/UNIT<.064:return
        if l>=2 and n[2]==rows[seq[l-2]][2] and (u-on[l-2])*n[8]/UNIT<.148:return
        result[j]=(u,b,*n[2:])
    return result

def align(times,stride,origin):
    # Dynamic programming with unequal binary values instead of equal n-tuples.
    states={times[0]:(0.,[times[0]])}
    for i,t in enumerate(times[1:],1):
        nexts={}
        closest=round((t-origin)/stride)
        for j in range(closest-2,closest+3):
            u=origin+j*stride
            for a,(cost,seq) in states.items():
                if u<=a or (i>1 and (u-a)//stride not in (1,2,3,4,6,8)):continue
                fee=cost+((u-t)/stride)**2
                if u not in nexts or nexts[u][0]>fee:nexts[u]=(fee,seq+[u])
        states=nexts
    if states:return min(states.values())[1]

def choices(rows,allowed):
    # No access to a neighboring pitch or an uncircled time here.
    for name,seq in family(rows):
        first=rows[seq[0]]
        start,d,mpb=first[6:]; scale=mpb/UNIT
        old=[rows[j][0] for j in seq]; keys=[rows[j][2] for j in seq];n=len(seq)
        if n<3 or min(b-a for a,b in zip(old,old[1:]))*scale<.056:continue
        if alternating(keys):
            if 'regular' in allowed and n>=4:
                # Shape one stroke, not independent timing noise. Lean on the
                # first note, gather speed, then leave space at the resolution.
                for amp in (.32,.24,.17):
                    gaps=[]
                    for i in range(n-1):
                        x=i/(n-2)
                        gaps.append(1+amp*(1.15*(i==0)+.63*(i==n-2)+.34*(-1)**i-.75*x))
                    z=[old[0]+round((old[-1]-old[0])*sum(gaps[:i])/sum(gaps)) for i in range(n)]
                    yield 'regular',paced(rows,seq,z)
                    # A grip can be busy during the first two alternations. Keep
                    # them locked, and build a contour only in the free tail.
                    if n>=8:
                        for pivot in (2,4):
                            tail=gaps[:n-1-pivot]
                            end=[old[pivot]+round((old[-1]-old[pivot])*sum(tail[:i])/sum(tail))for i in range(len(tail)+1)]
                            yield 'regular',paced(rows,seq,old[:pivot]+end)
            if 'tight' in allowed and n==3:
                for f in (.69,.8,.89):
                    yield 'tight',paced(rows,seq,[old[0]+round((t-old[0])*f)for t in old])
            continue
        if n<4:continue
        if 'pulse' in allowed or 'flat' in allowed:
            if 'pulse' in allowed:
                for step in (240,120):
                    z=align(old,step,start)
                    if not z:continue
                    if abs(z[-1]-old[-1])*scale>.1:continue
                    # Preserve the original touch around the intended values.
                    for a in (.91,.72):
                        trial=[round(t+a*(u-t)) for t,u in zip(old,z)]
                        yield 'pulse',paced(rows,seq,trial)
                        if n>=6:
                            # A support sharing the beginning can pin the first
                            # few notes in the line. Group only the free exit.
                            anchored=old[:3]+trial[3:]
                            yield 'pulse',paced(rows,seq,anchored)
                # Six equal gaps over one pulse become two groups of 2+1+1.
                if n==7 and .82*d <= old[-1]-old[0] <=1.13*d and d<=960:
                    z=[old[0]]+[start+round(d*i/8) for i in range(2,8)]
                    yield 'pulse',paced(rows,seq,z)
                if n==7 and abs(old[-1]-old[0]-960)<110:
                    z=[old[0]]+[old[0]+round(u*(old[-1]-old[0])/8) for u in (2,3,4,6,7,8)]
                    yield 'pulse',paced(rows,seq,z)
            if 'flat' in allowed:
                for f in (.24,.16):
                    z=[t+round(f*(old[j+1]-old[j-1])/2) if j%2 and j<n-1 else t for j,t in enumerate(old)]
                    yield 'flat',paced(rows,seq,z)
        if 'rush' in allowed and n<=6:
            for seconds in (.033,.022):
                yield 'rush',paced(rows,seq,[t+round(seconds/scale) for t in old])
        if 'arrive' in allowed:
            j=seq[-1]; a,b,*tail=rows[j]
            if b>=start+d and d>=1920 and n>=6 and any(k[5]==first[5]+1 for k in rows):
                for beat in (5/8,11/16):
                    target=start+round(d*beat)
                    if target>=a:continue
                    z=[old[0]+round((t-old[0])*(target-old[0])/(a-old[0])) for t in old]
                    yield 'arrive',paced(rows,seq,z)
            if not .044<(start+d-b)*scale<.42:continue
            for remaining in (.024,.052):
                q=rows.copy();q[j]=(a,start+d-round(remaining/scale),*tail)
                yield 'arrive',q
        if 'turn' in allowed and name=='strand' and n>=12:
            # Connect existing chord members by step on weak divisions. Do not
            # import a pitch, break the grip on a beat or replace the destination.
            from itertools import product
            tones=sorted(set(keys))
            if len(tones)>5:continue
            for i in range(1,n-3):
                # A two-note or three-note pickup into an existing anchor.
                # Keep chord tones on the beat. Do not introduce any pitch
                # outside the selected line, even as an unaccented neighbor.
                for width in (2,3):
                    if i+width>=n:continue
                    for middle in product(tones,repeat=width):
                        after=[keys[i-1],*middle,keys[i+width]]
                        if any(abs(b-a) not in (1,2,3,4) for a,b in zip(after,after[1:])):continue
                        if any(v not in (keys[0],keys[-1],max(keys)) and v!=keys[j]
                               for j,v in enumerate(middle,i) if abs((old[j]-start+480)%960-480)<85):continue
                        if not any(a<b<c or a>b>c for a,b,c in zip(after,after[1:],after[2:])):continue
                        prev=keys[i-1:i+width+1]
                        def bends(ps):
                            return sum((a-b)*(c-b)>0 for a,b,c in zip(ps,ps[1:],ps[2:]))
                        if bends(after)>=bends(prev):continue
                        q=rows.copy()
                        for j,k in zip(seq[i:i+width],middle):q[j]=(*rows[j][:2],k,*rows[j][3:])
                        yield 'turn',q
    if 'triple' in allowed:
        for slot in sorted({r[5] for r in rows}):
            ids=[j for j,r in enumerate(rows) if r[5]==slot and r[4]=='R' and r[3]=='place' and r[0]-r[6]>.18*r[7]]
            if not ids:continue
            start,d,mpb=rows[ids[0]][6:]
            if d not in (2880,5760):continue
            groups=[]
            for j in sorted(ids,key=lambda k:rows[k][0]):
                if not groups or rows[j][0]-rows[groups[-1][0]][0]>.05*d:groups.append([])
                groups[-1].append(j)
            if len(groups)!=3:continue
            for strength in (.97,.79):
                q=rows.copy()
                for block,f in zip(groups,(1/3,2/3,5/6)):
                    offset=round(strength*(start+d*f-rows[block[0]][0]))
                    for j in block:
                        a,b,*tail=rows[j];new=a+offset
                        q[j]=(new,b,*tail)
                        for k,v in enumerate(rows):
                            if v[5]==slot and v[2]==rows[j][2] and v[0]<a and 0<=a-v[1]<.09*d:
                                q[k]=(q[k][0],v[1]+offset,*q[k][2:])
                yield 'triple',q
    if 'octave' in allowed:
        for j,r in enumerate(rows):
            if r[4]!='R' or r[3]=='resolution':continue
            if any(k[4]=='L' and k[5]==r[5] and r[2]-k[2] in (12,24) and abs(r[0]-k[0])*r[8]/UNIT<.024 for k in rows):
                for delay in (.068,.045):
                    q=rows.copy();q[j]=(r[0]+round(delay*UNIT/r[8]),*r[1:])
                    yield 'octave',q

def ranked(rows,weights,allowed):
    original=features(rows)
    result=[];seen=set()
    for axis,group in choices(rows,allowed):
        if not group or group==rows or tuple(group) in seen:continue
        seen.add(tuple(group))
        if any(n[1]<=n[0] or (n[1]-n[0])*n[8]/UNIT<.023 for n in group):continue
        # Do not move a different gesture into the mask or reorder any pair.
        after=features(group)
        diff=[b-a for a,b in zip(original,after)]
        if diff[AXES.index(axis)]>=-.003:continue
        gain=-sum(a*b for a,b,k in zip(weights,diff,AXES) if k in allowed)
        move=max(max(abs(b[0]-a[0]),abs(b[1]-a[1]))*a[8]/UNIT for a,b in zip(rows,group))
        if move>(.57 if axis=='triple' else .29) or (move<.008 and all(a[2]==b[2] for a,b in zip(rows,group))):continue
        gain-=.12*move
        if gain>1e-4:result.append((gain,axis,group))
    return sorted(result,key=lambda r:-r[0])

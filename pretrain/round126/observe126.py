"""Listen to the actual scheduled keys. Ordinary calls, matched withdrawal, no draw retries."""
from pathlib import Path
from random import Random
from hashlib import sha256
from collections import Counter
from contextlib import nullcontext
from unittest.mock import patch
from statistics import median
from types import SimpleNamespace
import sys,json,gzip
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round120')]
from panel120 import run,report,moving,dominant,seeds,save,verify

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def tests(kind):
    if kind in ('known','other','late'):
        rng=Random('committed grips and timing '+kind)
        fresh=seeds if kind=='known' else rng.sample(range(2000000,5000000),12)
        for tag,score,window in (('pedal',report,(0,5)),('moving',moving,(3,4))):
            for seed in fresh:
                for level in (25,50,75,100):
                    yield f'{tag}-{seed}-{level}',dict(score,seed=seed,florid=level/100),window
    elif kind=='meter':
        for j,(sig,d,tempo)in enumerate([('2/4',2,55),('3/4',3,60),('4/4',4,58),('3/2',6,96),
                ('6/8',3,61),('9/8',4.5,72),('12/8',6,87)]):
            for fast in (False,True):
                for f in (.5,1.):
                    for seed in seeds[:2]:
                        text=' | '.join([f'D3*{d:g}']*5+[f'G2*{d:g}',f'A2:#*{d:g}',f'D3*{d:g}'])
                        yield f'{sig}-{seed}-{fast}-{int(100*f)}',dict(report,seed=seed,florid=f,meter=sig,
                            text=text,bpm=tempo*(2 if fast else 1)),(0,5)
    elif kind=='long':
        for index,bpm in enumerate([30,46,60,90,120]):
            for d in (4,8,16):
                for f in (.25,1.):
                    for seed in (51071,71107):
                        yield f'q{d}-{seed}-{bpm}-{int(100*f)}',dict(dominant,bpm=bpm,seed=seed,
                              text=dominant['text'].replace('G2*16',f'G2*{d}'),florid=f),(4,5)
    else:raise ValueError(kind)

def path(v,kind,mode):
    return L/(f'{v}-{kind}-{mode}.json.gz')

def patterns(upper,ms,distance):
    groups=[]
    for a,b,m in upper:
        if not groups or ms(a)-ms(groups[-1][0])>distance:groups.append((a,[]))
        groups[-1][1].append(m)
    c=Counter(attacks=len(upper),groups=len(groups),chords=sum(len(g)>1 for t,g in groups))
    # Blocks break a run. Count every eligible start, including overlaps.
    seq=[g[0]if len(g)==1 else None for t,g in groups]
    for j in range(len(seq)):
        for k in (1,2,3):
            sub=seq[j:j+2*k]
            if len(sub)<2*k or None in sub or len(set(sub[:k]))!=k:continue
            c[f'total{k}']+=1
            c[f'repeat{k}']+=sub[:k]==sub[k:]
    return c

def validate_timing(p,upper,clock,x,w,timing):
    from r110 import prefix110 as core
    sig=p['time_signature'];period,unit=core.size(sig)
    assert unit==w
    low=[(round(a*960),round((a+d)*960),m)for m,a,d,_ in p['bass']]
    foot,heard=core.observe(low,upper,clock,w,x)
    assert not foot[3]and (foot[2]or foot[0]and foot[8])
    if timing['now']!=heard[0]:return 'heard'
    phase=round(p['structure'][0]['beat']*960)
    if phase or timing['carried']:return 'unreplayed'
    skip=max(0,x//w-core.BAR_LIMIT*period-x//w%period)
    hist=[core.observe(low,upper,clock,w,t)for t in range(skip*w,x,w)]
    if len(hist)!=timing['history']:return 'length'
    probs=core.predict(sig,period,hist,foot,skip>0)
    def confidence(k):return float(probs[k])/float(sum(probs[2:11]))
    if any(abs(confidence(timing[k])-timing[z])>2.e-6 for k,z in (('was','before'),('now','after'))):
        return 'prefix'
    return 'exact'
def study(c,window):
    import reader,keyaudit
    from r117 import renew117
    p=reader.chains(**c)
    proof=verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    ms=lambda t:clock(t)/960000
    x,y=(round(p['bass'][j][1]*960)for j in window)
    upper=[(a,b,m)for a,b,m,h in ns if h==2]
    selected=[(a,b,m)for a,b,m in upper if x<=a<y]
    lower=[(a,m,h)for a,b,m,h in ns if h!=2 and x<=a<y]
    left=ms(x);dry=[];life=renew117.levels()
    for a,b,m in upper:
        if b<=x or a>=y:continue
        if ms(a)>left:dry.append(ms(a)-left)
        left=max(left,min(ms(b),ms(a)+life[m]))
    dry.append(max(0.,ms(y)-left))
    starts={(a,m)for a,b,m in upper}
    ends={(b,m)for a,b,m in upper}
    turns=Counter()
    timing=Counter()
    marked=[]
    for j,(slot,line)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        l,r=(round(960*z)for z in (slot['t'],slot['t']+slot['d']))
        if x<=l<y:
            turns['outside']+=sum(m not in slot['voicing']for a,b,m in selected if l<=a<r)
        speak=line.get('speaking')
        if not speak:continue
        assert j not in p['round024']['allocation']['fixed']
        entries=speak['contacts'];lifts=speak['lifts']
        turns['hosts']+=1
        for (t,m),(u,n)in zip(entries,lifts,strict=True):
            turns['marked']+=1
            assert l<=u<t<r and m==n and m in slot['voicing']
            turns['lost']+=(t,m)not in starts
            turns['liftMiss']+=(u,n)not in ends
            turns['grid']+=(t-l)%240==0
            marked.append((t,m))
        k=0
        for size in speak.get('groups',()):
            first=min(a for a,m in lifts[k:k+size])
            stop=entries[k+size-1][0]
            moving={m for a,m in entries[k:k+size]}
            turns['groups']+=1
            turns['unsupported']+=not any(a<=first and b>stop and m not in moving for a,b,m in upper)
            if size==2:
                spread=ms(stop)-ms(entries[k][0])
                turns['pair']+=1
                turns['together'if not spread else'brushed'if spread<=90 else'answer']+=1
            k+=size
        if 'groups'in speak:assert k==len(entries)
        for vote in speak.get('timing',()):
            start=vote['start'];w=vote['width']
            timing['trials']+=1
            timing['changed']+=vote['was']!=vote['now']
            timing[validate_timing(p,upper,clock,start,w,vote)]+=1
    times=[ms(x),*[ms(a) for a,b,m in selected],ms(y)]
    return dict(midi=proof['midi'],contacts=proof['contacts'],written=proof['signature'],hands=turns,
        timing=timing,rhythm=digest(marked),voiced=digest([m for a,b,m in selected]),bass=digest(lower),
        attack=patterns(selected,ms,0),grouped=patterns(selected,ms,60),dry=round(sum(dry),2),
        duration=round(ms(y)-ms(x),2),gap=round(max(b-a for a,b in zip(times,times[1:])),2))

def capture(v,kind,mode):
    spec=run.init(v)
    if mode=='ablate':
        module=__import__('r126.timing126',fromlist=['timing126'])
        fix=patch.object(module,'prefer',lambda *args:0.)
    elif mode=='native':fix=nullcontext()
    else:raise ValueError(mode)
    jobs=list(tests(kind));rows={}
    with fix:
        for tag,c,window in jobs:
            try:row=study(c,window)
            except ValueError as exc:row=dict(failed=str(exc)[:140])
            if 'failed'in row or any(row.get('hands',{}).get(k)for k in ('lost','liftMiss','unsupported'))or any(
                k in row.get('timing',{})for k in ('prefix','heard','length')):print(tag,str(row)[:690],flush=True)
            rows[tag]=row
            if len(rows)%16==0:print(v,kind,mode,len(rows),flush=True)
    L.mkdir(parents=True,exist_ok=True)
    data=dict(checkpoint=spec['checkpoint'],requests=digest(jobs),rows=rows)
    path(v,kind,mode).write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))

def read(v,kind,mode='native'):
    a=json.loads(gzip.decompress(path(v,kind,mode).read_bytes()))
    assert a['checkpoint']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['checkpoint']
    assert a['requests']==digest(list(tests(kind)))
    return a['rows']

if __name__=='__main__':capture(*sys.argv[1:])

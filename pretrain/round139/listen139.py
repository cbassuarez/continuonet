"""Measure proposals and the actual released keys separately. No feedback to the reader."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from hashlib import sha256
import json,gzip,sys
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round116')]
from cases139 import samples
from observe126 import run,patterns,digest,validate_timing,verify
from decay116 import measure

def balance(keys,sec,start,stop,pitches,samples):
    # Peak among currently held ranks of this pitch class. 100 ms stereo power
    # windows on the installed instrument, at 25 ms centers. No reverb or tail.
    meter,env=samples
    times=np.arange(sec(start)+.0125,sec(stop),.025)
    db=np.full((12,len(times)),-150.)
    for a,b,k,_ in keys:
        if a>=stop or b<=start:continue
        dur,curve=env[k]
        age=times-sec(a)
        valid=(age>=0)&(age<dur)&(times<sec(b))
        pos=np.rint((age[valid]-.05)/.025).astype(int).clip(0,len(curve)-1)
        db[k%12,valid]=np.maximum(db[k%12,valid],curve[pos]+meter['keys'][k]['peak'])
    r,t,f=db[list(pitches)]
    active=np.maximum.reduce([r,t,f])>-55
    def dur(mask):return int(np.count_nonzero(mask))*25
    return dict(active=dur(active),fifthOverBass=dur((f>-55)&(f>r+12)),
                thirdBehind=dur(active&(t<np.maximum(r,f)-12)),
                fifthBehind=dur(active&(f<np.maximum(r,t)-12)),
                together=dur(active&(t>=np.maximum(r,f)-12)&(f>=np.maximum(r,t)-12)))

def collapse(ns,lines,markers):
    # Reconnect only the named, actually sounded lifts. Replay cancellation
    # backwards so each stroke still has its original release time.
    closed={(a,m,h):b for a,b,m,h in ns}
    assert len(closed)==len(ns)
    extras=[]
    for j,r in enumerate(lines):
        mark=r.get('speaking',{})
        if any(mark.get(kind) for kind in markers):
            for (t,m),(u,n)in zip(mark['contacts'],mark['lifts'],strict=True):
                assert m==n and u<t
                extras.append((t,u,m))
    for t,u,m in sorted(extras,reverse=True):
        stop=closed.pop((t,m,2))
        origin,=[k for k,v in closed.items()if v==u and k[1:]==(m,2)]
        assert origin[0]<u<t<stop
        closed[origin]=stop
    return digest(sorted((a,b,m,h)for (a,m,h),b in closed.items())),len(extras)

def observe(c,w,meter):
    import reader,keyaudit
    from r117 import renew117
    from r127 import space127 as sp
    from r122 import speak122 as ss
    count=Counter()
    original=sp.targets,sp.preserves,ss.plan
    def targets(*args):
        result=original[0](*args)
        if result:count['candidates']+=len(result)
        return result
    def preserves(old,new,which):
        same=original[1](old,new,which)
        count['attempts']+=1
        if not same:
            count['changedGrip'if old.right.env.path!=new.right.env.path else 'otherDecline']+=1
        return same
    def plan(p,i,*args):
        trial=original[2](p,i,*args)
        if sp.allowed(p,i):
            count['planned'if trial else 'noPlan']+=1
        return trial
    with ExitStack()as stack:
        for obj,fn in [(sp,targets),(sp,preserves),(ss,plan)]:
            stack.enter_context(patch.object(obj,fn.__name__,fn))
        try:p=reader.chains(**c)
        except ValueError as err:return dict(failed=str(err)[-240:],trial=count)
    assert p['seed']==c['seed']
    evidence=verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    def sec(t):return clock(t)/960000000
    def ms(t):return sec(t)*1000
    x,y=[round(p['bass'][i][1]*960)for i in w]
    upper=[(a,b,m)for a,b,m,h in ns if h==2]
    selected=[n for n in upper if x<=n[0]<y]
    left=[n for n in ns if n[-1]!=2]
    line=p['voicelines']
    slots=p['structure']
    anchor,extent=collapse(ns,line,('remote139','landing141'))
    if not extent:assert anchor==digest(ns)
    proof=Counter()
    tags=[]
    for i,(s,r) in enumerate(zip(slots,line,strict=True)):
        msg=r.get('speaking')
        if not msg:continue
        if msg.get('remote139')or msg.get('landing141'):
            assert r['action']=='base'
            if msg.get('landing141'):
                proof['landing']+=1
                left_tick=round(s['t']*960)
                placements=[a for a,b,m in upper if a<msg['lifts'][0][0]and b>left_tick]
                assert placements and min(ms(u)for u,m in msg['lifts'])-ms(max(placements))>=449.99
                assert i<len(slots)-1
                cadence,=[d for d in p['cadential']['cadences']if d['arrival']==i]
                assert cadence['kind'] in ('half','evaded','phrygian') and cadence['level']!='terminal'
                if cadence['kind']=='phrygian':
                    roles=[(rank,m,n)for name,rank,m,n in cadence['motions'] if name=='upper_step']
                    assert len(roles)==1
                    rank,m,n=roles[0]
                    assert n-m==2 and s['voicing'][rank]==n and (s['b']-n)%12==0
                    assert any(b==left_tick and k==m for a,b,k in upper)
                    assert any(a==left_tick and k==n for a,b,k in upper)
                    assert all(k!=n for _,k in msg['contacts'])
                    assert all(k%12 in s['pcs'] for a,b,k in upper if left_tick<=a<left_tick+round(s['d']*960))
                proof[cadence['kind']]+=1
            else:assert msg['recovered'] and r['simplified']
            assert i not in p['round024']['allocation']['fixed']
            assert s['d']>=(3 if msg.get('landing141')else 4) and s['role']in ('_','53','6','63') and not s['part']
            assert c['instrument']=='harpsichord'and c['florid']>0
            assert not r.get('passage113') and not r.get('flow54')
            proof['recovered']+=1
            proof['recalled']+=bool(line[i+1].get('recalled140'))
            tags.append(i)
        l,h=round(s['t']*960),round((s['t']+s['d'])*960)
        for (t,m),(u,n)in zip(msg['contacts'],msg['lifts'],strict=True):
            assert m==n and l<=u<t<h and m in s['voicing']
            assert any(a==t and k==m for a,b,k in upper)
            assert any(b==u and k==m for a,b,k in upper)
        j=0
        for size in msg['groups']:
            start=min(t for t,m in msg['lifts'][j:j+size])
            stop=msg['contacts'][j+size-1][0]
            pitching={m for t,m in msg['contacts'][j:j+size]}
            assert any(a<=start and b>stop and k not in pitching for a,b,k in upper)
            j+=size
        assert j==len(msg['contacts'])
        for vote in msg['timing']:
            check=validate_timing(p,upper,clock,vote['start'],vote['width'],vote)
            proof['votes']+=1
            proof[check]+=1
            assert check=='exact',check
    gaps=[];last=ms(x);life=renew117.levels()
    for a,b,m in upper:
        if b<=x or a>=y:continue
        gaps.append(max(0,ms(a)-last))
        last=max(last,min(ms(b),ms(a)+life[m]))
    gaps.append(max(0,ms(y)-last))
    times=[ms(x),*[ms(a)for a,b,m in selected],ms(y)]
    dry={} if c['instrument']=='organ'else dict(uncovered=round(sum(gaps),2),longest=round(max(gaps),2))
    chord={}
    if w==(0,5) and c['key']=='Dm' and c['instrument']=='harpsichord':
        assert all(m==50 for m,_,_,_ in p['bass'][:5])
        chord=balance(ns,sec,x,y,(2,5,9),meter)
        chord['outside']=sum(m%12 not in (2,5,9)for a,b,m in selected)
        for name,pc in [('third',5),('fifth',9)]:
            cuts=[round(960*u[1])for u in p['bass'][:6]]
            chord[name]=sum(any(l<=a<h and m%12==pc for a,b,m in selected)for l,h in zip(cuts,cuts[1:]))
    return dict(midi=evidence['midi'],clock=evidence['clock'],keys=digest(ns),written=evidence['signature'],
                left=digest(left),contacts=len(ns),grips=digest([s['voicing']for s in slots]),
                duration=round(ms(y)-ms(x),2),changes=tags,cancel=anchor,extra=extent,trial=count,proof=proof,
                window=sum(x<=round(slots[i]['t']*960)<y for i in tags),**dry,balance=chord,
                gap=round(max(h-l for h,l in zip(times,times[1:])),2),attack=patterns(selected,ms,0),
                grouped=patterns(selected,ms,60),notes=digest(selected))

def capture(v,tags):
    spec=run.init(v)
    meter=measure()
    reference=json.loads((P/'round116/decay.json').read_bytes())
    assert reference==json.loads(json.dumps(meter[0]))
    for tag in tags:
        jobs=list(samples(tag));rows={}
        for k,c,w in jobs:
            assert k not in rows and not 841000<=c['seed']<850000
            try:r=rows[k]=observe(c,w,meter)
            except Exception:
                print(k,c,flush=True)
                raise
            if len(rows)%24==0 or r.get('extra')or 'failed'in r:print(v,tag,len(rows),k,r.get('failed',''),r.get('extra'),flush=True)
        run.write(L/f'{v}-{tag}.json.gz',dict(source=spec['after_sha256'],requests=digest(jobs),rows=rows))
        print(v,tag,len(rows),'done',flush=True)
def read(v,tag):
    data=json.loads(gzip.decompress((L/f'{v}-{tag}.json.gz').read_bytes()))
    assert data['source']==json.loads((P/f'round{v}'/'candidate.json').read_bytes())['after_sha256']
    assert data['requests']==digest(list(samples(tag)))
    return data['rows']
if __name__=='__main__':capture(sys.argv[1],sys.argv[2:])

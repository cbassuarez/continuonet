"""Rehearse three complete bass exercises against MR01. No checkpoint writes.

python -B pretrain/microrhythm/schulenberg.py [38 45 44] [--render]
The MR01 engine, original v20 take and sample bank are read-only.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import sys

import numpy as np
from listen import ROOT, RUN, ENGINE, BANK, rendered, gain, store, r
import adapter, assess10, keyaudit, substitution15, sound19, record, figures
import micro, voice20, pulse20, gait12, figcheck, sonority9

OUT = RUN.parent / 'micro-02'
Q = 960
SEED = 122202
V20 = ROOT / 'local/work/v20/results/sixths.json'
ORIGINAL = ROOT / 'local/outputs/Continuo-20-Sixths.mid'
BOOK = ROOT / 'local/work/schulenberg19'
EX45 = ('Bb3:53*2 A3:6-b5*2 | Bb3:53*4 | G3:53*2 F#3:6-5*2 | G3:53*4 | '
        'Eb3:53*2 D3:6-b5*2 | Eb3:53*2 B2:6-5*2 | C3:53*2 A2:6-b5*2 | '
        'Bb2:53*2 F2:53*2 | Bb2:53*4')
AA = ('D4 C#4:6 B3 F#3:6 | E3:5-6 D3 A3 D3 | D4*2 C#4:6*2 | '
      'B3:5-#6 A3 E3:#3 A3')
BB = ('A2*2 D3:5-6*2 | E3:n3 B2 F#3:#3 B2 | F#3:6*2 G3 F#3:6 | '
      'E3:5-6 D3 A3 D3')
EX44 = ' | '.join([AA,AA,BB,BB])


def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False,
                               default=lambda v:v.tolist())+'\n')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def notes(p):
    return sorted((round(a['on']*Q),round(a['end']*Q),a['m'],
                   0 if a['bass'] else 2 if a['hand']=='R' else 1) for a in p['actions'])


def organize(p):
    p['actions'].sort(key=lambda x:(x['on'],x['end'],x['m']))
    p['events']=[[n['m'],n['on'],n['end']-n['on'],int(n['bass'])] for n in p['actions']]


def item(p,m,start,stop,bass=False):
    a,b=round(start*Q), round(stop*Q)
    assert b>a,(m,start,stop)
    p['actions'].append(dict(m=m,on=a/Q,end=b/Q,hand='L' if bass else 'R',bass=bass))


def study(text,key,meter,bpm):
    src=figures.read(text,key,4)
    p=dict(instrument='harpsichord',expanded=text,sig=src['sig'],key=key,meter=4,time_signature=meter,
           length=src['length'],bass=src['events'],actions=[],plans=[],
           trajectory=[dict(mpb=round(60e6/bpm)) for _ in src['events']])
    for m,t,d,_ in p['bass']:
        item(p,m,t,t+d-(.22 if t+d==p['length'] else .07),True)
    return p


def curve(seed,slot,rank,keys,old):
    rng=np.random.default_rng([seed,slot,rank,122201])
    return micro.redistribute(adapter.model(),keys,old,rng,high=.210)


def grid(a,b,dt,gaps):
    return [a]+[a+round(s/dt) for s in np.cumsum(gaps)[:-1]]+[b]


def segment(slot,keys,before,after,kind='shake'):
    assert len(before)==len(after)==len(keys)
    assert before[0]==after[0] and before[-1]==after[-1]
    return dict(slot=slot,keys=keys,old=before,new=after,kind=kind)


def sixths():
    # Use the actual named take. Freeze the accomplished contacts, including later decisions.
    p=json.loads(V20.read_text())
    assert assess10.encode(p)==ORIGINAL.read_bytes()
    alt=deepcopy(p)
    by_key={(round(a['on']*Q),a['m']):a for a in alt['actions'] if not a['bass']}
    rows=[]
    for voice in alt['voicelines']:
        if voice.get('type')!='practice' or voice.get('family')!='shake':
            continue
        slot=voice['slot']
        path=voice['keys']
        old=voice['onsets']
        assert len(path)>=5 and micro.pivot(path)!=-1
        dt=alt['trajectory'][slot]['mpb']/1.e6/Q
        gaps=[(b-a)*dt for a,b in zip(old,old[1:])]
        new=grid(old[0],old[-1],dt,curve(p['seed'],slot,voice['rank'],path,gaps))
        pcs=alt['structure'][slot]['pcs']
        for i,m in enumerate(path[:-1]):
            n=by_key[old[i],m]
            end=round(n['end']*Q)
            # Preserve the existing 17 ms pre-attack lift and non-harmonic cap.
            lift=round(.017/dt)
            def release(ts):
                z=ts[i+1]-lift
                return z if m%12 in pcs else min(z,ts[i]+round(.177/dt))
            assert release(old)==end,(slot,m,end,release(old))
            done=release(new)
            assert (done-new[i])*dt>=.037
            n.update(on=new[i]/Q,end=done/Q)
            for line in voice['voices']:
                for key in line:
                    if key[:2]==[m,old[i]]:
                        assert key[2]==end
                        key[1:]=[new[i],done]
        voice['onsets']=new
        rows.append(segment(slot,path,old,new))
    organize(alt)
    return [p,alt],rows


def oscillation(main,upper,lower,count,turn):
    # Complete same-key returns. A change of neighbor may come before the last pair.
    return [main,upper]*((count-1)//2-turn)+[main,lower]*turn+[main]


def falling():
    # Three voices. A written 6 to diminished 5 occupies the next two quarters,
    # then moves down by step while the bass rises. Mark only the preceding consonance.
    p=study(' | '.join([EX45]*2),'Bb',[2,2],96)
    assert len(p['bass'])==30 and p['length']==72
    # Onset, duration, middle voice, soprano. Sustained middles bridge each 6 to 5.
    supports=[(0,2,74),(2,2,72),(4,4,65),(8,2,70),(10,2,69),(12,4,62),
              (16,2,67),(18,2,65),(20,2,58),(22,2,62),(24,2,55),(26,2,60),
              (28,2,53),(30,2,57),(32,4,53)]
    upper=[(0,3,77),(3,1,75),(4,4,74),(8,3,74),(11,1,72),(12,4,70),
           (16,3,70),(19,1,68),(20,2,67),(22,1,67),(23,1,65),(24,2,63),
           (26,1,65),(27,1,63),(28,2,62),(30,2,60),(32,4,62)]
    ornaments={4:(75,72,7,0),12:(72,69,9,1),20:(68,65,7,0),32:(63,60,7,1),
               40:(75,72,13,2),48:(72,69,15,2),56:(68,65,9,1),68:(63,60,11,2)}
    poses=[p,deepcopy(p)]
    seconds=p['trajectory'][0]['mpb']*1e-6
    dt=seconds/Q
    # Feed the reference clock its own actual oscillations. Each side inherits the
    # same phrase extent, so the alternative cannot change subsequent choices.
    trace=pulse20.Trace()
    clock=SimpleNamespace(pulse20=trace,clock='full',
                          kb=SimpleNamespace(ticks=lambda s:round(s/dt),sec=lambda t:t*dt))
    rows=[]
    for base in [0,36]:
        for t,d,m in supports:
            for piece in poses:
                item(piece,m,base+t,base+t+d-(.55 if base+t==32 else .07))
        for t,d,m in upper:
            a=base+t
            stop=a+d-(.5 if a==32 else .22 if a==68 else .10 if a+d in (8,16,22,44,52,58) else .035)
            if a not in ornaments:
                for piece in poses:
                    item(piece,m,a,stop)
                continue
            hi,lo,count,tail=ornaments[a]
            keys=oscillation(m,hi,lo,count,tail)
            rng=np.random.default_rng([SEED,a,2,2082])
            old=[]
            for _ in range(count-1-tail*2):
                old.append(voice20.Player.step20(clock,m,hi,old,rng))
            trace.add(old)
            if tail:
                last=float(np.clip(np.median(old[-2:])*1.22,.092,.158))
                old.extend([round(last/dt)*dt]*(tail*2))
            end=a*Q+round(sum(old)/dt)
            assert end/Q<stop-.20
            base_ticks=grid(a*Q,end,dt,old)
            changed=grid(a*Q,end,dt,curve(SEED,a,2,keys,old))
            rows.append(segment(a,keys,base_ticks,changed))
            for piece,times in zip(poses,[base_ticks,changed]):
                for j,(key,v) in enumerate(zip(keys,times)):
                    z=stop if j==count-1 else (times[j+1]-round(.017/dt))/Q
                    item(piece,key,v/Q,z)
    for piece in poses: organize(piece)
    return poses,rows


# Each beat holds a lower key and a list of soprano attacks. Only the treble
# divides. Keep 5 to 6 figures, held beats and structural arrivals in place.
# This is a new three-part realization, not the four-part appendix answer.
GAVOTTA=[
 [(66,[74,73]),(64,[69,71]),(66,[74,73]),(62,[69,67])],
 [(67,[71,73]),(66,[74,73]),(64,[73,71]),(66,[69])],
 [(66,[78,76]),(66,[74,73]),(69,[76,74]),(69,[73,71])],
 [(62,[66,68]),(64,[69,71]),(68,[71]),(69,[73])],
 [(61,[64,66]),(61,[69,67]),(66,[69]),(66,[71])],
 [(67,[71,69]),(62,[66,64]),(70,[73]),(71,[74])],
 [(62,[69,71]),(62,[74,73]),(67,[71,69]),(62,[69,71])],
 [(67,[71,73]),(66,[74,76]),(64,[73]),(66,[74])]]
DOUBLES={
 (0,0):[74,73,71,73],(0,1):[69,71,73,76],(0,2):[74,73,71,69],(0,3):[74,73,71,69],
 (1,1):[74,76,74,73],(1,2):[73,71,69,71],
 (2,0):[78,76,74,73],(2,1):[74,76,78,74],(2,2):[76,74,73,71],(2,3):[73,74,73,71],
 (3,1):[69,71,73,69],
 (4,0):[64,66,67,69],(4,1):[71,69,67,69],
 (5,0):[71,73,71,69],(5,1):[66,64,66,69],
 (6,0):[69,71,74,73],(6,1):[74,73,71,69],(6,2):[71,73,74,71],(6,3):[69,71,73,69],
 (7,1):[74,76,78,74],(7,2):[73,71,69,73]}


def gavotta():
    p=study(EX44,'D',[4,4],108)
    assert p['length']==64
    poses=[p,deepcopy(p)]
    rows=[]
    beats=[]
    for part in (0,4):
        for repeat in (0,1):
            for j in range(part,part+4):
                for k,(m,path) in enumerate(GAVOTTA[j]):
                    fixed=(j,k) in [(1,0),(3,0),(7,0)]
                    keys=DOUBLES.get((j,k),path) if repeat else path
                    beats.append((m,keys,fixed))
    dt=p['trajectory'][0]['mpb']/1e6/Q
    # Tie each repeated support. Lift before a move, leaving clear 5–6 attacks.
    for t,(m,path,fixed) in enumerate(beats):
        if t==0 or m!=beats[t-1][0]:
            b=t+1
            while b<len(beats) and m==beats[b][0]:
                b+=1
            for piece in poses:
                item(piece,m,t,b-(.2 if b in (16,32,48,64) else .08))
        dest=beats[t+1][1][0] if t+1<len(beats) else None
        size=len(path)
        if size==1 or fixed:
            for piece in poses:
                for i,key in enumerate(path):
                    item(piece,key,t+i/size,t+(i+1)/size-(.20 if t%16==15 else .112 if i+1==size and key==dest else .044))
            continue
        # Known landing is an anchor only. Identical random streams, same note lifts.
        seconds=dt*Q
        grids=[]
        for arm in ('baseline','pairs'):
            adapter.ARM=arm
            x=gait12.phrase(np.linspace(0,seconds,size+1),path+[dest],seconds,
               np.random.default_rng([SEED,44,t]),bind=True,timing='inegal',
               bpm=60/seconds,meter=4,beat=t%4,accent=t%4==0,
               last=dict(preference=0.,slope=0.))
            assert x and len(x['pairs'])==size//2,t
            ticks=[t*Q+round(u/dt) for u in x['on']]
            assert ticks[::2]==list(range(t*Q,(t+1)*Q+1,2*Q//size))
            grids.append(ticks)
        for piece,ticks in zip(poses,grids):
            for i,key in enumerate(path):
                lift=.055 if i+1==size and key in (dest,beats[t+1][0]) else .022
                item(piece,key,ticks[i]/Q,(ticks[i+1]-round(lift/dt))/Q)
        for i in range(0,size,2):
            rows.append(segment(t,(path+[dest])[i:i+3],grids[0][i:i+3],grids[1][i:i+3],
                                'croches' if size==2 else 'diminutions'))
    adapter.ARM='baseline'
    for piece in poses: organize(piece)
    return poses,rows


def validate(label,p,midi,dest):
    events,clock,q=keyaudit.decode(midi)
    assert sorted(map(tuple,events))==notes(p)
    physical=keyaudit.scan(events,clock,q)
    assert physical['passed'] and q==Q
    fing=substitution15.solve(events,clock,q)
    assert fing['passed'] and substitution15.verify(events,clock,q,fing['assignments'])
    save(dest/'fingers.json',fing)
    written=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    assert not written['misses'] and written['bass']['pitches_and_onsets_match']
    h=sonority9.analyze(midi,p)
    assert not h['alerts']
    assert not any(h['summary'][k] for k in ['weak','missing','unresolved','hard'])
    facts=dict(midi_sha256=sha256(midi).hexdigest(),fingering_passed=True,contacts=len(events),
               bass=sum(tr==0 for a,b,m,tr in events),literal=written['hits'],
               physical=physical['counts'],figures=h['summary'])
    if label=='38':
        facts['continuo']=dict(assess10.validate(midi,p))
        facts['sixths']=sound19.verify(midi)
        assert not facts['continuo']['cadential_gaps']
    else:
        # Check the actual sounded step at every cadence and diminished fifth.
        def arrival(t,before,after):
            edge=round(t*Q)
            assert any(h==2 and m==before and edge-Q*.25<=b<=edge for a,b,m,h in events)
            assert any(h==2 and m==after and a==edge for a,b,m,h in events)
        if label=='45':
            for base in [0,36]:
                for t,x,y in [(4,75,74),(12,72,70),(20,68,67),(24,65,63),
                              (28,63,62),(32,60,62)]:
                    arrival(base+t,x,y)
            facts['steps']=12
        else:
            for base in [0,16]:
                arrival(base+15,68,69)
                arrival(base+32+7,70,71)
                arrival(base+32+15,73,74)
            facts['steps']=6
    return facts


def compare(ps,rows):
    left,right=ps
    clk,sec=record.clock(left)
    assert clk==record.clock(right)[0] and left['length']==right['length']
    allowed=[dict(),dict()]
    changed={}
    for row in rows:
        old,new=row['old'],row['new']
        row['start']=round(.13+sec(old[0]/Q),4)
        row['end']=round(.13+sec(old[-1]/Q),4)
        delta=[round(1000*(sec(b/Q)-sec(a/Q)),3) for a,b in zip(old,new)]
        row['ms']=delta
        row['max_ms']=max(map(abs,delta))
        k=row['kind']
        v=changed.setdefault(k,dict(planned=0,moved=0,over_15ms=0,attacks_moved=0,peak_ms=0))
        v['planned']+=1
        v['moved']+=int(old!=new)
        v['over_15ms']+=int(row['max_ms']>=15)
        v['attacks_moved']+=sum(d!=0 for d in delta)
        v['peak_ms']=max(v['peak_ms'],row['max_ms'])
        for side,ts in enumerate((old,new)):
            for i,(key,tick) in enumerate(zip(row['keys'][:-1],ts)):
                assert (key,tick) not in allowed[side]
                allowed[side][key,tick]=(row['slot'],i)
            assert all((m,t) in {(n,a) for a,b,n,h in notes(ps[side]) if h==2}
                       for m,t in zip(row['keys'],ts))
    assert sum(v['over_15ms'] for v in changed.values())>=2
    def context(side):
        return [(a,b,m,h) for a,b,m,h in notes(ps[side]) if h!=2 or (m,a) not in allowed[side]]
    assert context(0)==context(1)
    assert len(notes(left))==len(notes(right))
    return dict(changes=changed,locked_contacts=len(context(0)),gestures=rows,
                seconds=sec(left['length'])+1.8,clock_equal=True)


CASES={'38':sixths,'45':falling,'44':gavotta}


def run(label,audio):
    folder=OUT/label
    if (folder/'review').exists():
        raise ValueError('Sealed case. Use a fresh output directory.')
    assert digest(ENGINE/'timing.json')=='b1902761b3fef4712661d92f3fe52752770e874270d044aafa1faa5442c1d42e'
    for line in (BOOK/'SHA256SUMS').read_text().splitlines():
        checksum,name=line.split()
        assert digest(BOOK/name)==checksum
    ps,rows=CASES[label]()
    stats=compare(ps,rows)
    print(label,stats['changes'],flush=True)
    mids=[]
    for p,arm in zip(ps,['reference','study']):
        dest=folder/arm
        dest.mkdir(exist_ok=True,parents=True)
        data=assess10.encode(p)
        (dest/'piece.mid').write_bytes(data)
        mids.append(data)
        stats[arm]=validate(label,p,data,dest)
    assert mids[0]!=mids[1]
    if audio:
        stereo=[rendered(p,midi) for p,midi in zip(ps,mids)]
        a,b=stereo
        assert a.shape==b.shape and not np.array_equal(a,b)
        first=min(row['start'] for row in rows if row['max_ms']>0)
        assert np.max(abs(a[:r.frames(first)]-b[:r.frames(first)]))<.00002
        scale=gain(stereo)
        levels=[]
        for arm,wave in zip(('reference','study'),stereo):
            info=store(folder/arm/'piece',wave*scale)
            levels.append(info['integrated_lufs_and_peak_dbtp'])
        assert abs(levels[0][0]-levels[1][0])<=.3
        assert max(v[1] for v in levels)<-2.
        stats.update(audio=dict(levels=levels,frames=len(a),gain=scale,sr=r.SR))
        print(label,stats['seconds'],levels,flush=True)
    save(folder/'evidence.json',stats)


if __name__=='__main__':
    for name in [s for s in sys.argv[1:] if s!='--render'] or CASES:
        run(name,'--render' in sys.argv)

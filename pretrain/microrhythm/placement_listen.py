"""Two statements of a chaconne in C. A controlled illustration, separate from the free run."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys

from placement_example import (OUT, W, priority, item, organize, notes, Q, record, study, assess10,
                               keyaudit, sonority9, figcheck, fingers, rendered, save, gain, store)
from grounds import LINE, MODEL, gc, seed, adapter
from schulenberg import digest
import audition

DEST=OUT/'ground'
BASS=LINE+' | A2:53*3 | F3:53*3 | G2:754-753*3 | C3:3*3'
HARMONY=[(0,48,'53'),(3,47,'63'),(6,45,'53'),(9,52,'53'),(12,53,'53'),(14,52,'63'),
         (15,50,'53'),(18,43,'753'),(21,48,'53'),(24,45,'53'),(27,53,'53'),
         (30,43,'754'),(31.5,43,'753'),(33,48,'3')]
SCALE=[m for m in range(45,85) if m%12 in (0,2,4,5,7,9,11)]
# A fixed pool per phrase. A tie goes to the earliest attack in either ordering.
GROUPS=[([3,6,9],[0,-1,0],{'speed':.61}),
        ([12,15],[0,1,0],{'speed':.53}),
        ([22.5,24,25.5,31.5],[0,1,0,1,0],{'speed':.67}),
        ([39,42,45],[-1,0],{'quick':True}),
        ([48,51],[1,0,-1,0],{'unit':.088,'weights':[1,1,1.35,1]}),
        ([58.5,60,61.5,67.5],[0]+[1,0]*3,{'unit':.116})]


def ground():
    p=study(' | '.join([BASS]*2),'C',[3,4],91)
    p['meter']=3
    assert p['length']==72
    for j,n in enumerate(p['trajectory']):
        n['mpb']=round(60e6/[91,94,95,92,92,95,96,89,84,91,89,85,79][j%13])
    for n in p['actions']:
        if n['on']%36 in (21,33):n['end']=n['on']+2.72
    hosts={}
    for base in (0,36):
        def add(m,a,b):
            item(p,m,base+a,base+b)
        def upper(m,a,b):
            hosts[base+a]=(m,base+b)
            add(m,a,b)
        def chord(ms,a,b):
            for m in ms:add(m,a,b)
        # Keep the opening and the hand changes of Three turns in C.
        if not base:
            chord([60,64],0,2.88)
            upper(67,0,1.51)
            upper(69,1.555,1.97)
            upper(67,2,2.56)
            upper(65,2.59,2.935)
        else:
            add(60,.145,2.78)
            add(64,.085,2.78)
            upper(67,0,1.45)
            upper(72,1.5,1.94)
            upper(71,2,2.47)
            upper(69,2.52,2.9)
        add(59,3,5.87)
        add(62,3,4.91)
        upper(67,3,4.9)
        add(62,5,5.93)
        upper(65,5,5.52)
        upper(64,5.565,5.91)
        chord([60,64],6,8.78)
        upper(69,6,7.91)
        upper(72,8,8.535)
        upper(71,8.56,8.9)
        chord([64,67],9,11.92)
        upper(71,9,10.92)
        upper(69 if not base else 72,11,11.534)
        upper(71,11.56,11.968)
        add(69,12,13.89)
        upper(72,12,13.89)
        add(67,14,14.88)
        upper(72,14,14.49)
        upper(71,14.54,14.895)
        add(62,15,17.83)
        add(65,15,17.46)
        upper(69,15,16.93)
        upper(67,17,17.57)
        upper(65,17.61,17.90)
        chord([59,62],18,20.91)
        if not base:upper(65,18,20.957)
        else:
            upper(65,18,19.92)
            upper(67,20,20.445)
            upper(65,20.5,20.95)
        add(55,21.072,22.35)
        add(60,21.033,23.79)
        upper(64,21,22.43)
        add(64,22.54,23.8)
        upper(67,22.5,23.91)
        chord([60,64],24,26.85)
        upper(69,24,25.41)
        upper(72 if not base else 71,25.5,26.89)
        add(60,27,29.84)
        add(69,27,29.86)
        upper(72,27,31.414)
        chord([62,65],30,31.41)
        chord([62,65],31.5,32.89)
        upper(71,31.5,32.89)
        add(60,33,35.61)
        add(64,33.035,35.60)
        upper(72,33.075,35.76 if base else 35.46)
    organize(p)
    return p,hosts


def score(hosts,t):
    def context(a):return next(row for row in HARMONY[::-1] if row[0]<=a%36)
    local=t%36
    i=list(hosts).index(t)
    a,b=list(hosts)[i-1],list(hosts)[i+1]
    _,bass,fig=context(t)
    x=priority.describe(host=hosts[t][0],bass=bass,fig=[fig],signature='3/4',style='chaconne',
        beat=local%3,duration=2 if local<18 else 1.5,before=hosts[a][0],after=hosts[b][0],
        prev_bass=context(a)[1],next_bass=context(b)[1],resolving=local==31.5,
        close=local==31.5,bass_motion=context(a)[1]!=bass)
    return dict(t=t,site=x,parts=priority.score(W,x))


def plan(p,hosts):
    clock,sec=record.clock(p)
    rows=[]
    for i,(candidates,steps,params) in enumerate(GROUPS):
        sites=[score(hosts,t) for t in candidates]
        assert len({x['site']['duration'] for x in sites})==1
        assert all(x['parts']['eligible'] for x in sites)
        choices=[max(sites,key=lambda s:s['parts'][k])['t'] for k in ('meter','total')]
        print(i,choices,[(s['t'],round(s['parts']['meter'],2),round(s['parts']['total'],2)) for s in sites])
        keys=[SCALE[SCALE.index(67)+step] for step in steps]
        span=min(sec(hosts[t][1])-sec(t) for t in candidates)
        shape=gc.contacts(params,keys,span,seed('MR05 '+str(i)),MODEL,adapter.model())
        assert shape
        timed=[(step,a,z if j<len(steps)-1 else None) for j,(step,(_,a,z)) in enumerate(zip(steps,shape))]
        rows.append(dict(sites=sites,choices=choices,shape=timed))
    return rows


def play(p,hosts,rows,side):
    z=deepcopy(p)
    clock,sec=record.clock(z)
    expected=Counter(notes(p))
    for row in rows:
        t=row['choices'][side]
        m,end=hosts[t]
        dt=(sec(t+1)-sec(t))
        assert abs(sec(end)-sec(t)-dt*(end-t))<.001
        source=next(n for n in z['actions'] if n['on']==t and n['m']==m)
        z['actions'].remove(source)
        expected[round(t*Q),round(end*Q),m,2]-=1
        for step,a,b in row['shape']:
            key=SCALE[SCALE.index(m)+step]
            on=t+a/dt
            off=t+b/dt if b is not None else end
            item(z,key,on,off)
            expected[round(on*Q),round(off*Q),key,2]+=1
    organize(z)
    assert Counter(notes(z))==expected
    return z


def verify(p):
    data=assess10.encode(p)
    ns,tempos,ppq=keyaudit.decode(data)
    assert ppq==Q and notes(p)==sorted(map(tuple,ns))
    for base in (0,36):
        assert any(m==72 and a==(base+27)*Q and b>(base+31.4)*Q for a,b,m,h in ns)
        assert not any(m==72 and a==(base+30)*Q for a,b,m,h in ns)
    check=sonority9.analyze(data,p)
    report=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    print(len(ns),str(report['misses'])[:100],check['summary'],str(check['alerts'])[:225])
    assert not report['misses'] and report['bass']['pitches_and_onsets_match']
    assert not check['alerts'] and not check['summary']['weak']
    assert check['summary']['resolutions']==6 and check['summary']['prepared']==2
    return data,dict(fingers=fingers(data),summary=check['summary'],hits=report['hits'])


def main():
    assert not (DEST/'review').exists(),'preserve the blind review'
    p,hosts=ground()
    rows=plan(p,hosts)
    verify(p)
    takes=[play(p,hosts,rows,k) for k in range(2)]
    reports=[verify(z) for z in takes]
    if '--render' not in sys.argv:return
    assert sum(row['choices'][0]!=row['choices'][1] for row in rows)>=2
    assert reports[0][0]!=reports[1][0]
    audio=[rendered(z,data) for z,(data,_) in zip(takes,reports)]
    factor=gain(audio)
    assert len(audio[0])==len(audio[1])
    proof=[]
    for (data,checks),x,arm in zip(reports,audio,['reference','alternative']):
        dest=DEST/arm
        dest.mkdir(exist_ok=True,parents=True)
        (dest/'piece.mid').write_bytes(data)
        info=store(dest/'piece',x*factor)
        print(info)
        proof.append(dict(audio=info,arm=arm,midi=digest(dest/'piece.mid'),**checks))
    levels=[r['audio']['integrated_lufs_and_peak_dbtp'] for r in proof]
    assert abs(levels[0][0]-levels[1][0])<.3 and max(x[1] for x in levels)<-2
    save(DEST/'evidence.json',dict(ordered=['meter','total'],windows=rows,common_gain=factor,
        checks=proof,ground=BASS,scaffold=notes(p),weights=digest(OUT/'positions.json')))
    _,sec=record.clock(p)
    cuts=[(0,12,'First strain'),(12,24,'The answer'),(24,36,'Suspension'),(36,48,'Return'),
          (48,60,'The answer again'),(60,72,'Last close')]
    cues=[dict(label=label,start=round(.06+sec(a),4),end=round(.06+sec(b)+(1.5 if b==72 else 0),4))
          for a,b,label in cuts]
    save(OUT/'playlist.json',[dict(id='ground',title='Twice around in C',
        subtitle='A ground in triple time  ·  24 bars  ·  Harpsichord',
        focus='Where do the ornaments sit more naturally as the bass comes round again?',cues=cues)])


if __name__=='__main__':
    if '--page' in sys.argv:
        audition.HEADER=audition.HEADER.replace('Schulenberg','Continuo').replace(
            'Each exercise is shuffled separately.','The two takes are shuffled.')
        audition.build(OUT)
    else:main()

"""Three possible readings of the same prepared 4–3 over G."""
from copy import deepcopy
from pathlib import Path
import json
from plates import fingers
from schulenberg import (ROOT,Q,record,assess10,study,organize,item,keyaudit,figcheck,
                         rendered,sonority9,save,store,notes,r)
from listen import gain
import priority

OUT=ROOT/'local/rhythm/micro-05'
W=priority.load(OUT/'positions.json')
SCORE='C3:53*3 | F3:53*3 | G2:754-753*3 | C3:3*3'
TEMPO=72
NAMES=['C','C♯','D','E♭','E','F','F♯','G','G♯','A','B♭','B']
def pitch(m):return NAMES[m%12]+str(m//12-1)
def lower(x):return x.lower()


def verify(p):
    organize(p)
    data=assess10.encode(p)
    attacks,tempo,q=keyaudit.decode(data)
    assert notes(p)==sorted(map(tuple,attacks))
    check=sonority9.analyze(data,p)
    report=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    assert not report['misses'] and report['bass']['pitches_and_onsets_match']
    assert not check['alerts'] and not check['summary']['weak'],check
    assert check['summary']['resolutions']==2 and check['summary']['prepared']==1
    assigns=fingers(data)
    return data,dict(fingering=assigns,summary=check['summary'],figures=report['hits'])


def close():
    # The bass at 6 has a single attack. The C above it is already down.
    parts=[(0,3,48,(60,64,67),'53'),(3,3,53,(60,69,72),'53'),
           (6,1.5,43,(62,65,72),'754'),(7.5,1.5,43,(62,65,71),'753'),
           (9,3,48,(60,64,72),'3')]
    readings=[('Plain','C remains down across the new G. It falls to B, which rises to C.'),
              ('On B','A brief upper excursion on the leading note. The low D and middle F stay plain.'),
              ('On D','The same gesture in the lower part. The rising B is now left plain.')]
    tracks=[dict(name=k,description=d,mp3=f'map-{i}.mp3') for i,(k,d) in enumerate(readings)]
    ps=[study(SCORE,'C',[3,4],TEMPO) for _ in tracks]
    for p in ps:p['meter']=3
    rows=[]
    for i,(t,d,bass,chord,symbol) in enumerate(parts):
        for j,key in enumerate((bass,*chord)):
            name=pitch(key)
            played=[False,j==3 and i==3,j==1 and i==3]
            held=(i==2 and j==3) or (i==3 and j==0)
            role='Written bass'
            detail='The bass is fixed. Its movement changes what the other voices can do.'
            layers=[]
            if j:
                before=parts[i-1][3][j-1] if i else None
                after=parts[i+1][3][j-1] if i<4 else None
                if i==1 and j==3:after=71
                x=priority.describe(host=key,bass=bass,signature='3/4',beat=t%3,duration=4.5 if j==3 and i==1 else d,style='sarabande',
                    before=before,after=after,prev_bass=parts[i-1][2] if i else None,
                    next_bass=parts[i+1][2] if i<4 else None,fig=[symbol],
                    preparation=j==3 and i==1,resolving=j==3 and i==3,
                    bridge=j==3 and i==1,bass_motion=i in (1,2,4),attack=not held,
                    opening=i==0,close=i==3,arrival=i==4,ending=i==4)
                pr=priority.score(W,x)
                if not held:layers=[round(pr[k],4) for k in ('meter','figure','line')]
                role=['Opening sonority','Before the bass change','Against the suspension',
                      'Approach to C','Arrival'][i]
                detail=f'{name} sounds above {pitch(bass)}. '
                if i==1 and j==3:
                    role='Preparation'
                    detail+='Keep the same finger down as F changes to G. This attack prepares the fourth.'
                elif held:
                    role='Suspended fourth'
                    detail='This is the C from the previous bar. The bass moves under it. The key stays down until just before the resolution, so there is no fresh onset here.'
                elif i==3:
                    role={1:'Tenorizans · D to C',2:'Seventh · F to E',3:'Cantizans · B to C'}[j]
                    detail={1:'This D descends a whole tone to C. Compare a quick upper E on this part with one on B in the top part.',
                            2:'This F is the seventh over G. Let it fall a semitone to E. Its job differs from that of either voice heading into C.',
                            3:'The suspended C has fallen to B. Now the leading note rises a semitone to C. Its resolution of the fourth and its new cadential role coincide.'}[j]
                elif after is not None:
                    detail+=f'Its next planned pitch is {pitch(after)}.'
                else:detail+='The cadence has arrived. This study lets the chord settle.'
                for side,p in enumerate(ps):
                    if held:continue
                    end=7.5 if i==1 and j==3 else t+d
                    end-=.20 if i==4 else .086
                    if played[side]:
                        dt=60/TEMPO
                        item(p,key,t,t+.084/dt)
                        item(p,key+1 if key==71 else key+2,t+.096/dt,t+.166/dt)
                        item(p,key,t+.18/dt,end)
                    else:item(p,key,t,end)
            elif i in (2,3):
                role='Bassizans · G to C'
                detail='One G supports two successive figures, 7–5–4 and 7–5–3. The bass moves to C at the next bar.'
            rows.append(dict(id=f'{i}-{j}',voice=j,beat=t,duration=d,key=key,name=name,
                             role=role,detail=detail,held=held,layers=layers,played=played))
    audio=[];checks=[]
    for i,p in enumerate(ps):
        data,info=verify(p)
        (OUT/f'map-{i}.mid').write_bytes(data)
        ns=notes(p)
        def sounded(m,t):return any(k==m and h==2 and a==round(t*Q) for a,b,k,h in ns)
        assert not sounded(72,6) and sounded(72,3) and sounded(71,7.5)
        assert all(sounded(m,9) for m in (60,64,72))
        assert all(any(k==m and h==2 and 8.9*Q<=b<=9*Q for a,b,k,h in ns) for m in (62,65,71))
        audio.append(rendered(p,data));checks.append(info)
    factor=gain(audio)
    for i,x in enumerate(audio):checks[i]['audio']=store(OUT/f'map-{i}',x*factor,True)
    save(OUT/'map-audit.json',checks)
    save(OUT/'map.json',dict(title='One cadence, three voices',tempo=TEMPO,beatsPerBar=3,
        description='The bass rises a fourth. Hear the held fourth resolve, then compare the two parts that move to C. Each version changes just one voice.',
        lead=.13,bars=4,seconds=len(audio[0])/r.SR,notes=rows,tracks=tracks))
    print([(row['role'],row['layers'],sum(row['layers'])) for row in rows if row['beat']==7.5])


if __name__=='__main__':close()

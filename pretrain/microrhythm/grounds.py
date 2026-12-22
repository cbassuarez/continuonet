"""MR04 listening pieces. The registrations and rendering path are shared with the earlier studies."""
import json,sys
from pathlib import Path
import numpy as np
from plates import OUT, FORMS, MODEL, gc, seed, shifted, fingers
from schulenberg import (Q, adapter, item, organize, notes, study, record, assess10, sonority9, figcheck,
                         keyaudit, r, rendered, save, store)

LINE='C3:53*3 | B2:63*3 | A2:53*3 | E3:53*3 | F3:53*2 E3:63 | D3:53*3 | G2:753*3 | C3:53*3'


def ground():
    p=study(' | '.join([LINE]*3),'C',[3,4],91)
    p['meter']=3
    assert p['length']==72
    # A little more space at both cadences. The three turns of the ground
    # have the same bass, including its breathing and the length of its upbeat.
    for j,n in enumerate(p['trajectory']):
        n['mpb']=round(60e6/[91,94,95,92,92,95,96,89,84][j%9])
    for n in p['actions']:
        if int(n['on'])%24==21:n['end']=n['on']+2.72
    cues=[]
    clock,sec=record.clock(p)
    def cue(q,label,detail):
        cues.append(dict(label=label,start=round(.13+sec(base+q),4),detail=detail))
    def note(m,a,b):
        item(p,m,base+a,base+b)
    def at(q):
        return next(mpb*1e-6 for t,s,mpb in clock[::-1] if t<=round((base+q)*Q))
    def play(q,events):
        for m,t,u in events:
            note(m,q+t/at(q),q+u/at(q))
    def grip(q,end,keys,starts=None):
        for pitch,t in zip(keys,starts or [0]*len(keys),strict=True):
            note(pitch,q+t/at(q),end)
    def gesture(q,end,uid,keys,**overrides):
        row=dict(FORMS.get(uid,{}),**overrides)
        if 'steps' in row:assert len(keys)==len(row['steps'])
        assert abs((sec(base+end)-sec(base+q))-(end-q)*at(q))<.001
        events=gc.contacts(row,keys,(end-q)*at(q),seed(uid+str(base+q)),MODEL,adapter.model())
        assert events,uid
        play(q,events)
    for i in range(3):
        base=i*24
        if i==0:
            cue(0,'The theme','Follow the G at the top down to E. A rising answer takes the melody up to C, then the seventh F resolves down to E.')
            grip(0,2.88,[60,64])
            note(67,0,1.51)
            note(69,1.555,1.97)
            note(67,2,2.56)
            note(65,2.59,2.935)
        elif i==1:
            cue(0,'Coulé · one finger stays','Listen inside the opening third. C stays down as D leads up to E. G arrives above both.')
            gesture(0,2.84,'fr-a-207',[60,62,64],hold=[0],unit=.09)
            note(67,.41,1.50)
            note(69,1.54,1.98)
            gesture(2,2.55,'fr-a-201',[67,65,67],speed=.52)
            note(65,2.59,2.92)
        else:
            cue(0,'Descending spread','The top voice enters first. The other fingers join it from above to below.')
            grip(0,2.78,[64,60],[.058,.101])
            note(67,0,1.52)
            note(69,1.56,1.955)
            note(67,2,2.52)
            note(65,2.55,2.91)
        # A change of hand position on the first inversion.
        note(59,3,5.87)
        note(62,3,4.91)
        if i==0:
            note(67,3,4.9)
        elif i==1:
            cue(3,'Suspension · a gap','The upper G waits while B and D are already sounding. There is no extra key.')
            note(67,3.32,4.9)
        else:
            cue(3,'Anschlag · crossing G','F♯ leaps past its destination to A before settling on G. Compare it to the single approach next.')
            play(3,[(66,0,.057),(69,.067,.149),(67,.16,1.9*at(3))])
        note(62,5,5.93)
        note(65,5,5.52)
        note(64,5.565,5.91)
        note(60,6,8.77)
        note(64,6,8.78)
        if i==0:note(69,6,7.91)
        elif i==1:
            cue(6,'Port de voix · a lean','A written lower approach takes half the available time before the upper A. The next chord gets a short upper return.')
            gesture(6,7.91,'fr-a-204',[67,69])
        else:gesture(6,7.91,'short',[67,69],quick=True)
        note(72,8,8.535)
        note(71,8.56,8.9)
        grip(9,11.92,[64,67])
        if i==0:note(71,9,10.92)
        elif i==1:gesture(9,10.92,'de-ma-v05b',[71,72,71],speed=.5)
        else:
            cue(9,'Mordente · one extra key','F♯ brushes the E minor chord and leaves. The G above it keeps sounding.')
            play(9,[gc.crushed(66,.6,seed('gas'),MODEL,exact=True)])
            note(71,9,10.92)
        note(69,11,11.534)
        note(71,11.56,11.968)
        note(69,12,13.89)
        if i==0:note(72,12,13.89)
        elif i==1:
            cue(12,'Pincé · twice','Two quick lower B touches on the same C. The next short B is an ordinary step.')
            gesture(12,13.89,'fr-a-202',[72,71,72,71,72],speed=.58)
        else:
            cue(12,'Doppelschlag','D, C, B, C. The return occupies more time than the first two notes.')
            gesture(12,13.89,'de-ma-iv22b',[74,72,71,72],unit=.078)
        note(67,14,14.88)
        note(72,14,14.49)
        note(71,14.54,14.945)
        note(62,15,17.83)
        note(65,15,17.46)
        if i==0:note(69,15,16.93)
        elif i==1:
            cue(15,'Aspiration · an early lift','The A lets go well before G, leaving the lower notes to ring.')
            note(69,15,16.31)
        else:note(69,15,16.94)
        note(67,17,17.57)
        note(65,17.61,17.90)
        grip(18,20.91,[59,62])
        if i==0:note(65,18,20.957)
        elif i==1:
            cue(18,'Tremblement','A single longer upper shake before the cadence. Listen for the wider opening and the settling note.')
            gesture(18,20.957,'fr-a-101',[67,65]*4,unit=.124)
        else:
            cue(18,'Acciaccatura · a chordal clash','The extra C lands with B, D and F over G. C lifts first. F goes down to E at the final cadence.')
            note(60,18,18+.112/at(18))
            note(65,18,20.957)
        grip(21,23.74 if i==2 else 23.43,[55,60,64],[.047,.022,0])
    organize(p)
    return p,cues


def output(uid,title,subtitle,description,p,cues):
    dest=OUT/'readings'
    dest.mkdir(exist_ok=True)
    midi=assess10.encode(p)
    check=sonority9.analyze(midi,p)
    errors=keyaudit.scan(*keyaudit.decode(midi))['violations']
    written=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    print(uid,len(p['actions']),written['hits'],check['summary']['resolutions'],
          check['alerts'],errors[:3],flush=True)
    assert not written['misses'] and written['bass']['pitches_and_onsets_match']
    assert not check['alerts'] and not check['summary']['weak']
    plan=fingers(midi)
    x=rendered(p,midi)
    level,peak=r.meter(x)
    x*=10**(min(-19.8-level,-2.4-peak)/20)
    info=store(dest/uid,x,True)
    print(info,flush=True)
    (dest/(uid+'.mid')).write_bytes(midi)
    save(dest/(uid+'.json'),dict(performance=p,fingers=plan,sonority=check,
          figures=written['hits'],audio=info))
    for j,c in enumerate(cues):
        c['end']=cues[j+1]['start'] if j+1<len(cues) else info['seconds']
    return dict(id=uid,title=title,subtitle=subtitle,description=description,mp3='readings/'+uid+'.mp3',
                duration=info['seconds'],cues=cues)


def make():
    p,cues=ground()
    x=output('ground','Three turns in C','A ground with two variations',
        'Eight bars return twice. Hear the line first, then the changes of touch and finally the added keys inside the chords. This is a composed study using several authors’ gestures.',p,cues)
    save(OUT/'ground.json',x)


if __name__=='__main__':make()

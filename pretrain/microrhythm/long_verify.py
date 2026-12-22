"""Rebuild the long phrases, break three joins deliberately, and decode the playlist."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
from long_clausula import audit,plan,play
from long_ear import OUT,DEST,corrette,durante,fantasie,gasparini,heinichen
from schulenberg import Q,assess10,keyaudit,organize,r,save
from plates import fingers


def load(name):
    return json.loads((OUT/name).read_text())


def bad_joins():
    rows,key,n,bpm=corrette(False)
    path=plan(rows,key,n)
    p,data,proof=play(rows,key,n,bpm,decorate=True)
    starts=[x['quarter'] for x in proof['points']]
    t=starts[n-1]
    source,dest=proof['leading_notes'][0]
    rejected=[]
    for label in ['early release','missing arrival','broken pedal']:
        alt=deepcopy(p)
        seq=alt['actions']
        if label=='early release':
            v=next(x for x in seq if x['end']==t and x['m']==source)
            v['end']-=.125
        elif label=='missing arrival':
            seq.remove(next(x for x in seq if x['on']==t and x['m']==dest))
        else:
            pedal=next(x for x in seq if x['bass'] and x['end']==t)
            seq.append(dict(pedal,on=t-8))
            pedal['end']=t-8.15
        organize(alt)
        midi=assess10.encode(alt)
        # Confirm this is a coherent MIDI file that is physically playable.
        assert midi!=data and fingers(midi)['passed']
        try:
            audit(alt,midi,rows,path,n,starts,proof['route'],False)
        except AssertionError:rejected.append(label)
        else:raise AssertionError(label)
    return rejected


def regression():
    checks={}
    for name,source,dec,rep in [('corrette',corrette(False),True,False),
            ('corrette-print',corrette(True),False,True),('heinichen',heinichen(False),True,False),
            ('heinichen-print',heinichen(True),False,True),('cpe',fantasie(),False,False),
            ('durante',durante(),True,False),('gasparini6',gasparini(True),False,False),
            ('gasparini7',gasparini(False),False,False)]:
        p,data,proof=play(*source,decorate=dec,repeat=rep)
        assert data==(DEST/(name+'.mid')).read_bytes()
        assert bool(proof['route'])==dec
        points=proof['points']
        ns,tm,q=keyaudit.decode(data)
        assert q==Q
        changes=0
        sets=[]
        for s in points:
            a=round(s['quarter']*q)
            chord={m%12 for x,y,m,h in ns if x<=a<y}
            if not sets or chord!=sets[-1]:sets.append(chord)
            if a:
                # A fresh bass attack or held bass always sounds under a change.
                assert any(x<=a<y and h==0 for x,y,m,h in ns)
                changes+=1
        if name.startswith('corrette'):
            assert len(sets)==37 and len(points)==39
            assert [(a//q,(b-a)//q) for a,b,m,h in ns if h==0 and m==43 and b-a>=100*q]==[(24,116)]
            assert points[-1]['octave']
            if not rep:assert 67 in points[-1]['held']
        if name.startswith('heinichen'):
            assert len(sets)==24 and points[16]['bass']==43 and points[15]['bass']==50
        checks[name]=dict(columns=changes+1,consecutive_pitch_sets=len(sets),
                          leading=proof['leading_notes'],midi_sha256=sha256(data).hexdigest())
    # Move the held-bass example to a fresh transposition, no source pitches.
    rows,key,n,bpm=durante()
    transposed=[replace(x,bass=x.bass+2,moves=tuple(((m+2)%12,d) for m,d in x.moves)) for x in rows]
    p,data,proof=play(transposed,'D',n,bpm,decorate=True)
    assert proof['leading_notes'][0][0]%12==1 and proof['route']
    checks['durante_transposed']=dict(leading=proof['leading_notes'])
    return checks


def decode(name):
    raw=r.ff('-v','error','-i',str(OUT/name),'-f','f32le','-ar',str(r.SR),'-ac','2','-')[0]
    y=np.frombuffer(raw,'<f4').reshape(-1,2)
    assert np.isfinite(y).all() and .04<np.max(np.abs(y))<.99,name
    return y


def listen():
    pl=load('playlist.json');index=(OUT/'index.html').read_text()
    result={}
    for x in pl['long']:
        name=x['mp3']
        y=decode(name)
        assert name in index
        for step in x['stages']:
            assert step['label'].strip()
            a=r.frames(step['start'])
            assert a<len(y) and np.max(np.abs(y[a:a+r.frames(.2)]))>.002
        result[name]=dict(duration=len(y)/r.SR,peak=float(np.max(np.abs(y))),points=len(x['stages']))
    for x in pl['pairs']:
        a,b=[decode(x[k]) for k in ('reference','mp3')]
        assert a.shape==b.shape and r.frames(x['end'])<=len(a)
        assert np.max(np.abs(a[r.frames(x['start']):r.frames(x['end'])]-b[r.frames(x['start']):r.frames(x['end'])]))>.02
        for k,y in zip(('reference','mp3'),(a,b)):
            assert x[k] in index
            result[x[k]]=dict(duration=len(y)/r.SR,peak=float(np.max(np.abs(y))))
    return result


if __name__=='__main__':
    assert __debug__
    checks=regression()
    neg=bad_joins()
    audio=listen()
    save(OUT/'verification.json',dict(replayed=checks,rejected=neg,decoded=audio))
    print(len(checks),'replays and transpositions,',len(neg),'broken joins rejected,',len(audio),'audio files')

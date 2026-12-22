"""Play printed contrasts in BWV 808. The trill realizations are editorial demonstrations."""
from pathlib import Path
import argparse
import json
from collections import Counter
from zipfile import ZipFile
from hashlib import sha256
import numpy as np

from keyboard import ROOT, PPQ, archives, notation
from listening import BANK, prepare, save

WORK = 'BWV808_03_Courante'
SECOND = .5
LEAD = .13
SCORE = ROOT/'local/specials/left/bach_en_fr_suites.zip'
# Over D the short shake ends on F sharp. Before the home G the short
# shake ends on B flat, and a longer one on A leads to the written G.
SHAKES = {('half',0.,1,66):(67,4), ('tonic',-4.,1,70):(72,4), ('tonic',-2.,1,69):(70,6)}


def read(path=SCORE):
    assert sha256(path.read_bytes()).hexdigest()==dict(archives())['bach_en_fr_suites']['sha256']
    with ZipFile(path) as z:
        h, _, _, heads, _, signs, _ = notation(z,WORK,Counter())
    clips = {}
    for label, bar, mark, tail in [('half','4','HC',6),('tonic','32','PAC',5)]:
        t, = [e['_tick'] for e in h if e['mn']==bar and e['cadence']==mark]
        assert {(s-t,v,k) for s,v,k in signs if -6*PPQ<=s-t<tail*PPQ} == {
            (int(on*PPQ),v,'ornamentShortTrill' if length==4 else 'ornamentTrill')
            for (kind,on,v,m),(aux,length) in SHAKES.items() if kind==label}
        notes = []
        for a,b,st,m,tie,name,v in heads:
            x, y = (a-t)/PPQ,(b-t)/PPQ
            if x>=tail or y<=-6:
                continue
            assert -6<=x<y<=tail
            if tie in ('-1','0'):
                n, = [old for old in notes if old[1:]==[x,st,m,v]]
                n[1] = y
            else:
                notes.append([x,y,st,m,v])
        assert min(m for a,b,s,m,v in notes if a==0)==(50 if label=='half' else 43)
        clips[label]=notes
    return clips


def execute(label,notes,marked):
    performed, used = [],set()
    for a,b,st,m,v in notes:
        key = (label,a,v,m)
        if st==1 and key in SHAKES and marked:
            aux,count = SHAKES[key]
            used.add(key)
            for j in range(count):
                performed.append([a+j*.19,a+(j+1)*.19 if j<count-1 else b,st,aux if j%2==0 else m])
        else:
            performed.append([a,b,st,m])
    if marked:
        assert used=={k for k in SHAKES if k[0]==label}
    events=[]
    for a,b,st,m in sorted(performed):
        on, stop = [LEAD+SECOND*(x+6) for x in (a,b)]
        next_on = min((LEAD+SECOND*(x+6) for x,_,_,q in performed if x>a and q==m),default=1e6)
        off = min(stop-.012,next_on-.052)
        assert off-on>.05 and next_on-on>.145
        events.append([round(on,6),round(off,6),st,m])
    return events


def audio(events,size):
    from instrument import render as r
    import sound
    out = np.zeros((size,2),dtype=np.float32)
    for start,stop,st,m in events:
        a,b = r.frames(start),r.frames(stop)
        y = r.voice('harpsichord',m,b-a)
        out[a:a+len(y)] += y[:size-a]
        z = .36*r.sample('release',m)
        out[b:b+len(z)] += z[:size-b]
    out = sound.room(out)
    out[-r.frames(.2):]*=np.linspace(1,0,r.frames(.2))[:,None]
    return out


def render(out):
    clips = read()
    out.mkdir(parents=True,exist_ok=False)
    prepare()
    from instrument import render as r
    assert (r.HERE/'samples.json').read_bytes()==(BANK/'samples.json').read_bytes()
    r.HERE = BANK
    results, recordings = {}, {}
    for label, notes in clips.items():
        bare, played = [execute(label,notes,x) for x in (False,True)]
        assert [n for n in bare if n[2]==2]==[n for n in played if n[2]==2]
        size = r.frames(max(b for _,b,_,_ in bare)+1.8)
        for version,events in [('notes',bare),('signs',played)]:
            key = label+'-'+version
            recordings[key] = audio(events,size)
            results[key] = dict(on_arrival_seconds=3.13, events=events)
    levels = [r.meter(x) for x in recordings.values()]
    gain = 10**(min(-19.8-max(v[0] for v in levels),-2.4-max(v[1] for v in levels))/20)
    for key,x in recordings.items():
        results[key].update(save(out/key,x*gain))
    both = np.concatenate([recordings['half-signs'],np.zeros((r.frames(.35),2),dtype=np.float32),
                           recordings['tonic-signs']])
    results['both'] = save(out/'both',both*gain)
    results['both']['landings'] = [3.13,round(3.13+len(recordings['half-signs'])/r.SR+.35,3)]
    print(results['both'])
    (out/'notes.json').write_text(json.dumps(results,indent=1)+'\n')


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,required=True)
    render(cli.parse_args().out.resolve())

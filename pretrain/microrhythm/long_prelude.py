"""A notated pedal point diagnostic. No learned performance or added notes."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'local/rhythm/micro-10/long/bwv924'
sys.path.insert(0, str(ROOT/'player'))
import record, keyaudit, substitution15
from instrument import render

BANK = ROOT/'local/pretrain/round-009/audio-player/instrument'
assert (BANK/'samples.json').read_bytes() == (render.HERE/'samples.json').read_bytes()
render.HERE = BANK

# JD Erickson, Mutopia 978, CC BY-SA 3.0 Unported. Consecutive sixteenths.
UPPER = [
    [76,84,79,77, 76,84,79,76, 74,84,77,76, 74,83,77,74],
    [72,83,76,74, 72,81,76,72, 71,81,74,72, 71,79,74,71],
    [69,79,72,71, 69,78,72,69, 71,77,74,72, 71,77,74,71],
    [67,76,72,71, 69,76,72,69, 66,74,71,69, 67,74,71,67],
    [64,72,69,67, 66,72,69,66, 62,72,71,69, 71,67,74,65],
    [67,64,65,74, 72,71,69,67, 77,74,75,72, 66,75,74,72],
    [71,74,71,67, 68,65,67,62, 63,66,69,72],
]
PPQ = 960
BPM = 80
MPB = round(60e6/BPM)
LEAD = .13


def score():
    # (quarter, duration in quarters, MIDI, track). Bass staves split by octave.
    yield 0,28,43,0
    yield 0,28,55,1
    for bar,keys in enumerate(UPPER):
        for j,p in enumerate(keys):
            yield 4*bar+j/4,.25,p,2
    # Upper voice rests for a sixteenth above D4 on the last beat of bar 17.
    yield 27,.5,62,2
    yield 27.25,.5,72,2
    yield 27.5,.5,65,2
    yield 27.75,.25,71,2
    yield 28,4,48,0
    for m in (60,64,67,72):
        yield 28,4,m,2


def name(p):
    return ('C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B')[p%12]+str(p//12-1)


def save(file,x):
    (OUT/file).write_text(json.dumps(x,indent=1,ensure_ascii=False)+'\n')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    events = sorted(score())
    notes = sorted((round(t*PPQ), round((t+d)*PPQ), m, h) for t,d,m,h in events)
    assert len(notes) == 119 and max(t+d for t,d,m,h in events) == 32
    save('score.json', [dict(bar=11+int(t//4), beat=1+t%4, q=t, duration_q=d,
           name=name(m), midi=m, track=h, prall=(t==18.5), fermata=(t==28)) for t,d,m,h in events])
    params = dict(key='C',sig=0,instrument='harpsichord',meter=4,
                  plans=[dict(id=bar-1,texture='BWV 924',start=(bar-11)*4) for bar in range(11,19)])
    mid = OUT/'literal.mid'
    record.midi(params,mid,[(0,0.,MPB)],[(m,a,b,h) for a,b,m,h in notes])
    decoded,tempo,q = keyaudit.decode(mid.read_bytes())
    assert q == PPQ and tempo == [(0,MPB)] and decoded == notes
    save('literal-keys.json',keyaudit.scan(decoded,tempo,q,lead=LEAD))
    save('literal-fingers.json',substitution15.solve(decoded,tempo,q))
    # One editorial lift. The middle voice F4 releases for the same finger to take E4.
    played = [(a,b-48 if b==28*q and m==65 else b,m,h) for a,b,m,h in notes]
    assert sum(x!=y for x,y in zip(notes,played)) == 1
    mid = OUT/'bwv924.mid'
    record.midi(params,mid,[(0,0.,MPB)],[(m,a,b,h) for a,b,m,h in played])
    decoded,tempo,q = keyaudit.decode(mid.read_bytes())
    assert decoded == played
    audit = keyaudit.scan(decoded,tempo,q,lead=LEAD)
    plan = substitution15.solve(decoded,tempo,q)
    plan['verified'] = plan['passed'] and substitution15.verify(decoded,tempo,q,plan['assignments'])
    save('fingers.json',plan)
    save('keys.json',audit)
    assert audit['passed'] and plan['verified']
    print('keys',audit['passed'],'fingers',plan['verified'],plan['failures'][:2],flush=True)
    events_s = [(m,LEAD+a*MPB/PPQ/1e6,(b-a)*MPB/PPQ/1e6,h!=2) for a,b,m,h in decoded]
    meta = dict(score_pdf_sha256=sha256((OUT.parent/'bwv924.pdf').read_bytes()).hexdigest(),
                midi_sha256=sha256(mid.read_bytes()).hexdigest(),notes=len(notes),
                quarter_bpm=BPM,pedal_quarters=28,pedal_seconds=28*MPB/1e6,
                notated_seconds=32*MPB/1e6,lead_seconds=LEAD,
                key_audit=audit['passed'],finger_check=plan['verified'])
    # Organ sustains the full pedal. Plucked samples decay normally without restriking.
    for inst,ranks in [('harpsichord',['harpsichord','release']),('organ',['organ8'])]:
        x = render.mix(events_s,ranks,60)
        x[-render.frames(.17):] *= np.linspace(1.,0.,render.frames(.17))[:,None]
        x *= min(.76/np.max(abs(x)),10**((-20-render.meter(x)[0])/20))
        args,buf = render.audio(x)
        mp3 = OUT/('bwv924-'+inst+'.mp3')
        render.ff('-v','error','-y',*args,'-b:a','192k',str(mp3),data=buf)
        raw = render.ff('-v','error','-i',str(mp3),'-f','f32le','-')[0]
        y = np.frombuffer(raw,'<f4').reshape(-1,2)
        assert len(x)==len(y) and .05 < np.abs(y).max() < .985
        assert all(np.abs(y[render.frames(a):render.frames(a+.13)]).max()>.005 for m,a,d,h in events_s)
        meta[inst] = dict(duration=len(y)/render.SR,peak=float(np.abs(y).max()),
                          lufs_dbtp=render.meter(y),sha256=sha256(mp3.read_bytes()).hexdigest())
        print(inst,meta[inst],flush=True)
        save('audit.json',meta)


if __name__=='__main__':
    main()

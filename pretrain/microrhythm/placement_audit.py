"""Read back both unshuffled takes. No blind files, imports from the builder or new performances."""
from pathlib import Path
from hashlib import sha256
import json,sys,wave
import priority

R=Path(__file__).resolve().parents[2]/'local/rhythm'
M=R/'micro-05'
G=M/'ground'
sys.path.insert(0,str(R/'micro-01/engine'))
import keyaudit,substitution15


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check():
    refs=json.loads((M/'references.json').read_text())
    assert all(digest(R/'micro-04'/k)==v for k,v in refs['sha256'].items())
    info=json.loads((G/'evidence.json').read_text())
    model=priority.load(M/'positions.json')
    assert digest(M/'positions.json')==info['weights']
    source=set(map(tuple,info['scaffold']))
    scale=[m for m in range(128) if m%12 in (0,2,4,5,7,9,11)]
    out=[];measures=[];files=[]
    for side,record in enumerate(info['checks']):
        stem=G/record['arm']/'piece'
        midi=stem.with_suffix('.mid')
        assert digest(midi)==record['midi']
        notes,tm,q=keyaudit.decode(midi.read_bytes())
        assert keyaudit.scan(notes,tm,q)['passed']
        assert substitution15.verify(notes,tm,q,record['fingers']['assignments'])
        raw=keyaudit.clock(tm)
        def ms(t):return raw(t)/q/1000
        plain=set(source)
        remaining=set(map(tuple,notes))
        assert len(remaining)==len(notes)
        times=[]
        for window in info['windows']:
            sites=window['sites']
            row=max(sites,key=lambda z:priority.score(model,z['site'])[info['ordered'][side]])
            assert window['choices'][side]==row['t']
            t=round(q*row['t'])
            host=row['site']['host']
            old,=[x for x in plain if x[0]==t and x[2]==host and x[3]==2]
            plain.remove(old)
            gesture=sorted(x for x in remaining if x[3]==2 and t<=x[0]<old[1] and x not in plain)
            assert gesture[0][0]==t and gesture[-1][1]==old[1] and gesture[-1][2]==host
            seq=[]
            for (a,b,m,_),(step,expected,release) in zip(gesture,window['shape'],strict=True):
                assert step==scale.index(m)-scale.index(host)
                assert abs(ms(a)-ms(t)-expected*1000)<.5
                if release is not None:assert abs(ms(b)-ms(t)-release*1000)<.5
                remaining.remove((a,b,m,2))
                seq.append(ms(a)-ms(t))
            times.append(seq)
        assert remaining==plain
        assert len(times)==6
        for bar in (0,36):
            # Require the same C5 across the change to G, then B at the written boundary.
            assert any(a==(bar+27)*q and b>(bar+31.4)*q and m==72 for a,b,m,h in plain)
            assert any(a==(bar+31.5)*q and m==71 for a,b,m,h in notes)
        measures.append((tm,times,set(map(tuple,notes))))
        path=stem.with_suffix('.wav')
        with wave.open(str(path),'rb') as f:
            assert f.getnchannels()==2 and f.getsampwidth()==3
            files.append((f.getparams(),f.readframes(f.getnframes())))
        out.append(dict(midi=digest(midi),wav=digest(path),gesture_attacks_ms=times,
                        unmodified_notes=len(remaining),attacks=len(notes)))
    (ta,a,sa),(tb,b,sb)=measures
    assert ta==tb and sa!=sb
    delta=max(abs(x-y) for u,v in zip(a,b,strict=True) for x,y in zip(u,v,strict=True))
    assert delta<1.
    assert files[0][0]==files[1][0]
    left,right=[f[1] for f in files]
    # Full-track room convolution can differ by one 24-bit quantization step.
    def sample(data,i):return int.from_bytes(data[i:i+3],'little',signed=True)
    first=next(i//6 for i in range(0,len(left),3)
               if abs(sample(left,i)-sample(right,i))>1)/files[0][0].framerate
    assert first>2
    count=sum(w['choices'][0]!=w['choices'][1] for w in info['windows'])
    print(json.dumps(dict(arms=out,max_attack_offset_difference_ms=delta,
        identical_midi_contacts=len(sa&sb),first_difference_above_one_pcm_step_s=first,
        moved=count,reviewed_mr04_references_unchanged=True),indent=1))


if __name__=='__main__':check()

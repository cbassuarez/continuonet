"""Targeted regression only. Search at most 20 short pairs for a genuinely new key."""
from itertools import product
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,ROOT,init,source,checked,digest,encode
from validate import save

PLAYER=ROOT/'local/round038/player-16c2763d2d43'


def cases():
    # Keep unrelated positions quiet so an E flat introduced by D's neighbor
    # has a chance of being the first such key in the complete performance.
    for prep,mode,seed in product(('C3:64*2 F2:6*2 | ','Bb2*2 D3:6*2 | ','',
                                   'F2:6*2 C3:64*2 | ','C3*2 F2:6*2 | '),
                                  ('85n3','853'),(71102,38183)):
        text=prep+'Ab2:763*2 G2:'+mode+'*2'
        n=len(text.replace('|',' ').split())
        cfg=dict(key='Cm',text=text,passes=2,meter='4/4',bpm=72,school='continuo',seed=seed,
                 instrument='organ',timing='micro',rh_options={'omit':[i for i in range(2*n) if i!=n-1]})
        yield cfg,n-1


def reference(m):
    # A4=415. On the instrument's chain, each ordinary fifth is the fourth root of five.
    chain=('Eb','Bb','F','C','G','D','A','E','B','F#','C#','G#')
    names=('C','C#','D','Eb','E','F','F#','G','G#','A','Bb','B')
    steps=chain.index(names[m%12])-chain.index('A')
    octave,remainder=divmod(m-69-steps*7,12)
    assert remainder==0
    return 415.0*(5**.25)**steps*2.0**octave


def verify(p):
    import reader
    data=reader.verified38(p)
    raw=source(p,data)
    pitches={m for a,b,m,h in raw[0]}
    table={int(m):v for m,v in p['temperament']['target_hz'].items()}
    assert pitches==set(table)
    assert all(math.isclose(reference(m),v,rel_tol=1.e-12) for m,v in table.items())
    return digest(data),raw,table


def main():
    archive=PLAYER.with_suffix('.zip')
    checked(archive,'782938bdeb41d9b4dfa7d118158bf5b725aef2a4eae5547788a2d6f9babbe669')
    init(PLAYER)
    import reader
    rows=[]
    calls=0
    for cfg,i in cases():
        row=dict(request=dict(cfg,answer=i))
        rows.append(row)
        calls+=1
        try:baseline=reader.chains(**cfg)
        except reader.NoReading:
            row['status']='NoReading'
            continue
        calls+=1
        trial=reader.chains(**cfg,answer=i)
        old,x,first=verify(baseline)
        new,y,second=verify(trial)
        log=trial['round024']['answer38']
        assert log['reference']==old
        assert x[1:]==y[1:] and first.items()<=second.items()
        row.update(status=log['status'],ordinary=old,answer=new)
        assert (old!=new)==(log['status']=='played')
        if old==new:continue
        extra=sorted(set(y[0])-set(x[0]))
        host,=set(x[0])-set(y[0])
        assert len(extra)==3 and host==(extra[0][0],extra[2][1],extra[2][2],2)
        a,b,m,h=extra[1]
        assert h==2 and abs(m-host[2]) in (1,2)
        unique=set(second)-set(first)
        row.update(auxiliary=m,gained=sorted(unique))
        if unique:
            assert unique=={m} and str(m) not in baseline['temperament']['target_hz']
            assert sum(k==m for _,_,k,_ in y[0])==1
            assert 'answer38' not in baseline['round024']
            assert str(m) in trial['temperament']['target_hz']
            row.update(expected_hz=reference(m),target_hz=second[m],host=host,added=extra)
            break
    assert calls<=40
    result=dict(script=digest(Path(__file__).read_bytes()),archive=digest(archive.read_bytes()),
                calls=calls,trials=rows,witness=bool(rows[-1].get('gained')))
    save(HERE/'tuning.json',result)
    print(len(rows),calls,rows[-1])


if __name__=='__main__':
    main()

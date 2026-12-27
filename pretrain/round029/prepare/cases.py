"""Original short exercises. The third is a parameter, never inferred from the style."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
import re,json
HERE=Path(__file__).resolve().parent

# key, meter, ground, third alteration for V, finish, tempo, passes
LINES=[
('Gm','6/8','G2*1.5 Bb2:6*1.5 | C3*1.5 D3*1.5 | Eb3:763*1.5 D3:85{}3*1.5','#','G2*3',75,3),
('Cm','4/4','C3 F2 G2 C3 | F2*2 G2*2 | Ab2:763*2 G2:85{}3*2','n','C3*4',82,2),
('Em','3/4','E3*2 D3:6 | G2*2 A2 | C3:763*2 B2:85{}3','#','E3*3',78,3),
('Dm','6/8','D3*1.5 C3:6*1.5 | Bb2*1.5 F2:6*1.5 | Bb2:763*1.5 A2:85{}3*1.5','#','D3*3',69,2),
('Am','4/4','A2*2 E3*2 | C3:6 D3 E3 A2 | F3:763*2 E3:85{}3*2','#','A2*4',90,2),
('Fm','3/4','F3*2 Eb3:6 | C3*2 Bb2 | Db3:763 C3:85{}3*2','n','F2*3',72,3),
('Bm','2/2','B2*2 D3:6*2 | E3 B2 F#2*2 | G2:763*2 F#2:85{}3*2','#','B2*4',86,3),
('Cm','6/8','C3*1.5 G3:6*1.5 | Ab3:763*1.5 G3:85{}3*1.5','n','C3*3',79,2),
]
SCHOOLS=('continuo','diruta','couperin','santamaria')


def signature(text):
    tokens=[q for q in text.split() if q!='|']
    keys=[]
    times=[]
    for token in tokens:
        a,_,d=token.partition('*')
        step,sign,octave=re.match(r'([A-G])([#b]?)([1-4])',a).groups()
        keys.append(12*int(octave)+'C D EF G A B'.index(step)+sign.count('#')-sign.count('b'))
        times.append(str(Fraction(d or '1')))
    return tuple(k-keys[0] for k in keys),tuple(times)


def panel():
    old=json.loads((HERE.parents[1]/'round028/frozen.json').read_bytes())
    used={signature(d['cfg']['text']) for p in ('pilot','test') for d in old[p]}
    rows=[]
    for i,(key,meter,text,sign,finish,bpm,passes) in enumerate(LINES):
        sig=signature(text)
        if sig in used:raise ValueError('Repeated transposition',i)
        used.add(sig)
        for j in range(6):
            seed=29001+6*i+j
            for instrument in ('harpsichord','organ'):
                for degree in ('V','v'):
                    cfg=dict(text=text.format(sign if degree=='V' else ''),key=key,meter=meter,
                        finish=finish,bpm=bpm,passes=passes,seed=seed,instrument=instrument,
                        school=SCHOOLS[(i+j)%4],timing='micro')
                    rows.append(dict(design=i,degree=degree,cfg=cfg))
    return rows


if __name__=='__main__':
    data=json.dumps(panel(),sort_keys=True,separators=(',',':'))+'\n'
    print(len(panel()),sha256(data.encode()).hexdigest())
    (HERE/'cases.json').write_text(data)

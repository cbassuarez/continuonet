"""Original diagnostic bass lines. One family per lead, host, and exit, before seed changes."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round126'))
from observe126 import report,tests,moving
from panel120 import dominant

# None of these hosts is a tonic 5/3. The RSI study keeps its own tonic families.
FAMILIES=[
    ('C','4/4','C3 A2 D3:6 G2','E3:6','F3 G2:7 C3 A2 D3 G2:4-3 C3'),
    ('C','3/4','C3 E3:6 D3 G2 E3:6','F3:53','A2 D3:7 G2 E3:6 F3 G2 C3'),
    ('C','6/8','A2 C3 G2:6','D3:53','F3 G2:7 C3 F3 G2:4-3 C3'),
    ('C','3/2','E3:6 C3 F3 A2','G2:53','C3 D3:6 E3:6 F3 D3 G2 C3'),
    ('Dm','4/4','D3 F3:6 G2 B♭2','A2:53','G2 C3:7 F3 E3:6 G2 A2:# D3'),
    ('Dm','3/4','F3 C3 D3 A2:#','B♭2:53','G2 A2:7 D3 F3:6 G2 A2:# D3'),
    ('Dm','6/8','D3 C3:6 B♭2','G2:53','E3:6 A2:7 D3 B♭2 G2 A2:# D3'),
    ('Dm','3/2','D3 B♭2 C3 A2:#','F3:6','G2 C3:7 F3 E3:6 G2 A2:# D3'),
    ('G','4/4','G2 C3 A2 D3','B2:6','C3 D3:7 G2 E3 A2 D3 G2'),
    ('G','3/4','G2 D3 B2:6 E3','C3:53','A2 D3:7 G2 B2:6 C3 D3:4-3 G2'),
    ('G','6/8','G2 B2:6 C3 A2','D3:53','B2:6 C3:6 D3 E3 C3 D3 G2'),
    ('G','3/2','G2 E3 B2:6','A2:53','C3 D3:7 G2 A2 D3:4-3 G2'),
    ('Am','4/4','A2 C3:6 D3 E3:#','F3:53','B2:6 E3:7 A2 G2 D3 E3:# A2'),
    ('Am','3/4','A2 D3 C3 G2','E3:6','F3 G2:7 C3 D3 B2:6 E3:# A2'),
    ('Am','6/8','C3 A2 E3:# F3','D3:53','G2 C3:7 F3 B2:6 E3:# A2'),
    ('Am','3/2','A2 F3 D3','B2:6','C3 G2:7 C3 F3 D3 E3:# A2'),
    ('F','4/4','F3 C3 D3 E3:6','B♭2:53','G2 C3:7 F3 D3 G2 C3 F3'),
    ('F','3/4','F3 A2:6 G2','C3:53','D3 G2:7 C3 A2:6 B♭2 C3:4-3 F3'),
    ('F','6/8','C3 F3 D3 G2','A2:6','B♭2 C3:7 F3 G2 C3:4-3 F3'),
    ('F','3/2','F3 G2 C3 A2:6','D3:53','B♭2 C3:7 F3 B♭2 G2 C3 F3'),
]

def unlike():
    for n,(key,meter,before,focus,after)in enumerate(FAMILIES):
        beat={'4/4':4,'3/4':3,'6/8':3,'3/2':6}[meter]
        def event(token,q=beat):return token.replace('♭','b')+'*'+str(q)
        # Prior bars vary the density. The last event in the lead is sometimes short.
        a=before.split()
        lead=[event(t)for t in a[:-2]]
        lead+=[' '.join(event(t,beat/2)for t in a[-2:])]
        tail=after.split()
        end=[event(tail[0]),' '.join(event(t,beat/2)for t in tail[1:3])]
        end+=[' '.join(event(t,beat/2)for t in tail[k:k+2])for k in range(3,len(tail)-2,2)]
        if len(tail)%2:end.append(event(tail[-2]))
        end.append(event(tail[-1]))
        assert sum(len(s.split()) for s in end)==len(tail)
        for j in range(8):
            dur=(2,3,2,2,2,2,3,2)[j]*beat
            text=' | '.join(lead+[event(focus,dur)]+end)
            amount=(.25,.5,.75,1.)[j%4]
            c=dict(report,text=text,meter=meter,key=key,closing='key',style='air' if j<4 else 'unspecified',
                   bpm=(44,62,78,54,65,87,50,73)[(j+n)%8],school=('santamaria','continuo','diruta','couperin')[(n+j//2)%4],
                   seed=532003+n*1003+j*61,florid=amount)
            yield f'line-{n:02d}-{j}',c,(len(a),len(a)+1)

def samples(tag):
    if tag=='transfer':
        sys.path.insert(0,str(D.parent/'round141'))
        from transfers141 import exercises
        yield from exercises(report)
    elif tag=='families':yield from unlike()
    elif tag=='explicit':
        for name,c,w in samples('controls'):
            if name.startswith('light-'):
                yield 'within-'+name,dict(c,light=list(range(*w))),w
    elif tag=='controls':
        # The 24-slot light mask extends beyond these scores.
        # Keep that initial invalid input as a negative along with valid masks above.
        for i,cfg in enumerate([report,moving,dominant]):
            w=[(0,5),(3,4),(4,5)][i]
            for j,seed in enumerate((71111,600381,605481,2486810,4049644)):
                for mode,opts in [('zero',dict(florid=0.)),('organ',dict(florid=1.,instrument='organ')),
                      ('light',dict(florid=.75,light=list(range(24)))),
                      ('omit',dict(florid=1.,rh_options=dict(omit=list(range(*w)))))]:
                    yield f'{mode}-{i}-{j}',dict(cfg,seed=seed,**opts),w
        for n,(key,host,other)in enumerate([('C','G2:4-3','C3'),('Am','E3:4-#','A2'),
                    ('C','G2:7','C3'),('Dm','A2:4-#','D3')]):
            for j in range(4):
                c=dict(report,text=f'{other}*4 | {host}*8 | {other}*4',key=key,closing='key',
                       seed=688177+n*111+j,florid=(j+1)/4)
                yield f'directed-{n}-{j}',c,(1,2)
    elif tag=='reported':
        for n in (0,.25,.50,.75,1.):
            yield f'five-{int(n*100)}',dict(report,florid=n),(0,5)
        for name,c,w in tests('late'):
            if name.startswith('moving-')and c['seed']in (2426358,4049644,2486810):yield name,c,w
    else:yield from tests(tag)

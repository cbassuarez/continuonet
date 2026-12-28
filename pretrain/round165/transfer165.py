"""New original basses for the two sealed readers. No audition or reseeding."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'round163'),str(D.parent/'round153')]
from exercises153 import section_seeds
from capture163 import capture,load,digest

BANK=[
 ('turnback','C','3/4','chaconne','C3*3 | D3*3 | A2*6 | E3:6*3 | F3*6 | D3*3 | B2:6*3 | G2*3 | C3*3'),
 ('vaulted','A','4/4','air','A2*4 | C#3:6*4 | B2*8 | G#2:6*4 | A2*4 | D3*4 | E3*2 A2*2'),
 ('paired','Dm','6/8','sicilienne','D3*3 | F3:6*3 | Bb2*6 | G2*3 | C3*6 | F3*3 | G3*3 | A2:#*3 | D3*3'),
 ('side','G','3/2','air','G2*6 | D3*6 | E3*6 | C3*3 A2*3 | B2:6*3 D3*3 | C3*6 | D3*6 | G2*6'),
 ('fifth','Em','4/4','toccata','E3*4 | B2*4 | A2*4 | G2*8 | C3*4 | D3*4 | F#3:6*4 | B2:#*4 | E2*4'),
 ('carried','F','2/2','air','F3*4 | Bb2*4 | D3*12 | G2*4 | C3*4 | Bb2*2 G2*2 | C3*4 | F2*4'),
 ('lever','Am','3/4','passacaille','A2*3 | C3:6*6 | D3*3 | E3:#*3 | F3*6 | C3*3 | B2:6*3 | E3:#*3 | A2*3'),
 ('echo','Bb','3/4','chaconne','Bb2*3 | Eb3*6 | C3*3 | F3*3 | D3:6*3 | G2*3 | Eb3*3 | F3*3 | Bb2*3'),
 ('wound','D','6/8','sicilienne','D3*3 | A2*3 | B2*3 | E3*6 | G2*3 | B2*3 | G2*3 | A2*3 | D3*3'),
 ('angle','Gm','2/4','air','G2*2 | Eb3*6 | C3*2 | Bb2:6*2 | A2:6*2 | C3*2 | D3:#*2 | G2*2'),
]

def sources(tag):
    out=[]
    for i,(name,key,meter,style,score)in enumerate(BANK):
        def add(label,seed,bpm,amount=1.,instrument='harpsichord',**options):
            c=dict(key=key,text=score,meter=meter,style=style,seed=seed,florid=amount,
                school=('continuo','diruta','santamaria','couperin')[(i+seed)%4],
                bpm=bpm,closing='key',timing='micro',instrument=instrument,passes=1,**options)
            out.append((name+'-'+label,c))
        if tag=='balanced':
            for mode,j,u in section_seeds(1320000+i*1900,4):
                add(f'{mode}-{j}',u,(50,67,92,112)[j])
        elif tag=='natural':
            for j in range(16):
                add(f'natural-{j}',1340000+i*16+j,(57,71,86,104)[j%4],(.5,.75,1.,1.)[j//4])
        elif tag=='controls':
            u=1341000+i*5
            add('organ',u,55,instrument='organ')
            add('zero',u+1,64,0.)
            add('single',u+2,61,stroke=dict(mode='wave',event=0,count=1))
            add('fan',u+3,61,stroke=dict(mode='fan',event=0,count=3))
            add('section',u+4,61,stroke=dict(mode='wave',event=0,count=3))
        else:raise ValueError(tag)
    return out
if __name__=='__main__':
    for tag in ('balanced','natural','controls'):
        print(tag,len(sources(tag)),digest(sources(tag)),flush=True)
        if len(sys.argv)>1:capture(sys.argv[1],tag,sources)

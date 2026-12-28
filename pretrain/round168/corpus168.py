"""Small independent keyboard exercises. All and only the seeds enumerated here remain in scope."""
from pathlib import Path
from hashlib import sha256
import json

# The index of a written plain chord on degree three. No returned D minor chaconne here.
DEV=[
 ('lake','Am','4/4','air',2,'A2*2 B2:6*2 | C3*4 | F3*2 G3*2 | E3:#3*2 A2*2'),
 ('fold','G','3/4','chaconne',1,'G2*3 | B2*3 | D3*3 | E3*3 | C3*3 | D3*3 | G2*3'),
 ('turn','Em','6/8','sicilienne',3,'E3*1 B2*2 | A2*3 | G2*3 | A2*2 B2:#3*1 | E3*3'),
 ('wind','C','2/2','air',2,'C3*4 | A2*4 | E3*4 | F3*2 D3*2 | G2*2 C3*2'),
 ('low','Gm','2/4','air',2,'G2*2 | Eb3*2 | Bb2*4 | A2:6*2 | D3:#3*2 | G2*2'),
 ('track','Bb','3/2','chaconne',3,'Bb2*3 Eb3*3 | F3*6 | D3*6 | C3*3 F3*3 | Bb2*6'),
 ('carry','Bm','4/4','toccata',1,'B2*4 | D3*4 | E3*2 C#3:6*2 | F#2:#3*2 B2*2'),
 ('leap','F','3/4','passacaille',3,'F3*3 | Bb2*3 | C3*3 | A2*3 | G2*3 | C3*3 | F2*3'),
]
FRESH=[
 ('slope','Dm','6/8','sicilienne',2,'D3*3 | G3*3 | F3*6 | E3:6*3 | A2:#3*3 | D3*3'),
 ('drop','D','4/4','air',3,'D3*2 E3*2 | G3*2 F#3*2 | B2*4 | G2*2 A2*2 | D3*4'),
 ('echo','Em','3/4','chaconne',2,'E2*3 | C3*3 | G2*3 | D3*3 | A2*3 | B2:#3*3 | E2*3'),
 ('lifting','Eb','3/4','air',1,'Eb3*3 | G3*3 | F3*3 | C3*3 | Bb2*3 | Eb3*3'),
 ('weave','A','3/2','passacaille',3,'A2*6 | D3*3 B2*3 | C#3*6 | D3*6 | E3*3 A2*3'),
 ('stairs','Cm','2/2','air',2,'C3*4 | F3*4 | Eb3*8 | Bb2*2 Ab2*2 | G2:n3*2 C3*2'),
 ('spark','C','2/4','toccata',3,'C3*1 G2*1 | C3*2 | E3*2 | D3*2 | G3*1 C3*1'),
 ('bow','Am','3/4','chaconne',3,'A2*3 | E3*3 | D3*3 | C3*3 | G2*3 | B2:6*3 | E3:#3*3 | A2*3'),
]

def substitute(text,pos,figure):
    words=text.split();loc=[j for j,w in enumerate(words)if w!='|'][pos]
    a,sep,b=words[loc].partition('*')
    assert sep=='*'and ':'not in a
    words[loc]=a+(':'+figure if figure else '')+sep+b
    return ' '.join(words)

def rows(split):
    if split in ('dev','fresh'):
        bank,begin=((DEV,1374000)if split=='dev'else(FRESH,1376000))
        for i,(name,key,meter,style,index,text)in enumerate(bank):
            for j in range(16):
                cfg=dict(key=key,text=text,meter=meter,style=style,seed=begin+i*32+j,passes=1,
                    bpm=(64,97,79,108)[j%4],timing=('micro','inegal')[j%2],closing='key',
                    school=('diruta','continuo','couperin','santamaria')[(i+j//4)%4],
                    instrument='organ'if j%5==0 else 'harpsichord',florid=(1.,.5,.75,1.)[j//4])
                if j>=8:cfg.update(finish=' '.join([s for s in text.split()if s!='|'][:2]),
                    continuation=dict(after=None,keep=sum(w!='|'for w in text.split())))
                yield f'{name}-{j}',cfg,index
        return
    assert split=='controls'
    for i,(name,key,meter,style,index,text)in enumerate(DEV+FRESH):
        for k,mark in enumerate(('53','6','63','6-5','4-3','5-6')):
            cfg=dict(key=key,text=substitute(text,index,mark),meter=meter,style=style,
                seed=1378000+i*10+k,passes=1,bpm=78,timing='micro',closing='key',
                school='couperin',instrument='harpsichord'if i%3 else 'organ',florid=1.)
            yield f'{name}-{mark}',cfg,index

def identity(split):
    return sha256(json.dumps(list(rows(split)),sort_keys=True,separators=(',',':')).encode()).hexdigest()

if __name__=='__main__':
    for split in ('dev','controls','fresh'):print(split,len(list(rows(split))),identity(split))

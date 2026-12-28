"""Independent synthetic exercises for R165. No external score, recorded performance or augmentation."""
FAMILIES=[
 ('plunge','C','3/4','chaconne','C3*2 G2*1 | E3:6*3 | F3*2 D3*1 | G2*3'),
 ('embroider','Dm','4/4','air','D3*1 F3*2 E3:6*1 | Bb2*4 | G2*2 A2:#*2 | D3*4'),
 ('offset','G','6/8','sicilienne','G2*1.5 E3*1.5 | C3*3 | B2:6*1 A2*2 | D3*3'),
 ('crest','Bb','2/2','gavotte','Bb2*4 | D3:6*2 G3*2 | Eb3*4 | C3*2 F3*2 | Bb2*4'),
 ('retrace','Am','3/4','passacaille','A2*3 | D3*1 G2*2 | C3*1 A2*2 | F3*3 | E3:#*3'),
 ('pedestal','F','3/2','sarabande','F2*6 | F2:6*2 Bb2*4 | D3*2 C3*4 | F3*6'),
 ('slope','Em','2/4','air','E3*1 C3*1 | A2*2 | B2:#*2 | G2*1 A2*1 | F#3:6*1 B2:#*1 | E2*2'),
 ('delayed','A','4/4','toccata','A2*4 | B2*4 | D3*1 E3*3 | C#3:6*2 D3*2 | E3*4'),
 ('glide','Gm','3/4','chaconne','G2*3 | Bb2*2 Eb3*1 | C3*3 | A2:6*2 D3:#*1 | G2*3'),
 ('inward','D','6/8','sicilienne','D3*3 | F#3:6*1.5 G2*1.5 | B2*3 | E3*1.5 A2*1.5'),
 ('circling','Cm','3/2','passacaille','C3*2 Ab2*4 | F3*6 | D3:6*2 Eb3*2 F3*2 | G2:n3*6'),
 ('answer','Eb','2/4','bourree','Eb3*2 | Ab2*2 | C3*1 G2:6*1 | Bb2*1 F3*1 | Bb2*2 | Eb3*2'),
]
def bank():
    for i,(family,key,meter,style,text) in enumerate(FAMILIES):
        for j in range(6):
            yield family,dict(key=key,meter=meter,style=style,text=text,passes=(2,3,2,3,2,4)[j],
                  instrument='organ' if j in (1,4) else 'harpsichord',
                  school=('continuo','diruta','santamaria','couperin')[(i+j)%4],
                  seed=637205+i*6+j,timing='micro',closing='key',
                  florid=(0,.75,.5,1,1,.75)[j],bpm=(77,68,93,55,81,99)[j])
def pilot():
    return dict(key='G',meter='3/4',text='G2*3 | C3*2 A2*1 | D3*3 | G3*3',passes=2,
                instrument='harpsichord',school='continuo',seed=637204,timing='micro',closing='key',
                florid=.75,bpm=76,style='air')

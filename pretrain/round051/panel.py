"""Eight original grounds. Two statements with a separate written close."""
LINES=[
 ('C','3/4','C3 E3:6*2 | D3 F3 G2'),
 ('Cm','3/4','C3 D3:6 Eb3 | D3:6 Ab2:763 G2:853'),
 ('F','2/2','F2 A2:6 G2*2 | Bb2*2 G2 C3'),
 ('G','4/4','G2 A2 B2:6 C3 | E3:6 A2 D3*2'),
 ('Dm','3/4','D3 F3:6 E3 | G3 A2 Bb2 | G2 Bb2:763 A2:85#3'),
 ('A','2/2','A2 C#3:6 B2 D3 | E3*2 F#3:6*2 | D3 B2 C#3:6 E3'),
 ('Am','4/4','A2 C3:6 F3 E3:# | D3*2 C3:6 B2 | F2 G2 B2:6 E3:#'),
 ('F','3/4','F2 G2 A2:6 | Bb2 C3 G2 | A2:6 Bb2 D3:6 | C3 Bb2 C3')
]
def cases():
    for idx,(key,meter,line) in enumerate(LINES):
        n=len(line.replace('|',' ').split())
        for h,instrument in enumerate(('harpsichord','organ')):
            for i in range(32):
                yield n,dict(key=key,meter=meter,text=line,bpm=78,passes=2,
                    finish=line[:2]+('*3' if meter=='3/4' else '*4'),seed=517000+100*idx+h*40+i,
                    timing='micro',instrument=instrument,school='continuo')

"""Original written exercises. All seed blocks are fixed before running the reader."""
def cases():
    for i,(key,meter,bpm,line,end) in enumerate([
        ('C','2/2',72,'C3 D3 F3 E3:6 | A2 F2 D3 G2','C3*4'),
        ('Dm','4/4',84,'D3*2 F3:6*2 | G3*2 E3:6*2 | D3*2 G2*2 | Bb2:763*2 A2:85#3*2','D3*4'),
        ('Cm','4/4',79,'C3*2 Eb3:6*2 | F3*2 D3:6*2 | C3*2 F2*2 | Ab2:763*2 G2:853*2','C3*4'),
        ('F','4/4',77,'F2 A2:6 Bb2 G2 | C3 D3 Bb2 C3 | A2:6 F2 G2 A2:6 | Bb2 G2 C3 C2','F2*4'),
        ('G','3/4',76,'G2*2 A2 | B2:6*2 C3 | E3*2 C3 | A2 D3*2','G2*3'),
        ('Am','2/2',71,'A2 B2 C3:6 A2 | D3 C3:6 B2 E3 | A2 D3 B2 C3:6 | D3 B2 F3:6 E3:#','A2*4'),
    ]):
        for h,inst in enumerate(('harpsichord','organ')):
            for seed in range(420000+i*100+h*30,420024+i*100+h*30):
                yield i,dict(key=key,meter=meter,bpm=bpm,text=line,passes=2,finish=end,
                             timing='micro',instrument=inst,school='continuo',seed=seed)

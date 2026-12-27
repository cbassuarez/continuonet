"""Four original shapes exposed only as a search for audible examples."""
def cases():
    designs=[
      ('D','3/4','D3*3 | F#3:6 G2*2 | E3:6*3 | A2*3 | D3*3 | B2*2 E3 | A2*3','D3*3'),
      ('Gm','4/4','G2*2 Bb2:6*2 | Eb3*2 C3*2 | D3:5#3*4 | G2*2 C3*2 | F3*2 Bb2*2 | A2:6*2 D3:5#3*2','G2*4'),
      ('C','4/4','C3*2 A2*2 | F3*2 D3*2 | G2*4 | C3*4 | E3:6*2 F3*2 | G2*4','C3*4'),
      ('Am','3/4','A2*3 | D3*3 | G2*3 | C3*3 | F2*2 G2 | E3:6*3 | D3*3 | E3:5#3*3','A2*3')]
    for i in range(32):
        key,meter,text,finish=designs[i%4]
        yield f'fresh-{i:02}',dict(text=text,key=key,finish=finish,meter=meter,bpm=76+((i//8)%2)*8,
            school=('continuo','couperin')[i//4%2],seed=595100+17*i,passes=1,instrument='harpsichord',
            timing='micro',closing='key')

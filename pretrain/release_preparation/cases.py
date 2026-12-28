DEV=[
 ('root','C','4/4','C3*2 F3*2 | C3:4-3*4 | D3*1 E3:6*1 G2*2'),
 ('unison','G','3/4','G2*3 | B2:6*3 | D3:4-3*3 | E3*2 A2*1'),
 ('bend','D','2/4','D3*1 B2*1 | A2:54-53*2 | G2*1 A2*1 | D3*2'),
 ('bound','F','3/4','F3*2 C3*1 | D3*3 | C3:4-3*3 | Bb2*2 C3*1'),
 ('step','Eb','4/4','Eb3*2 F3*2 | Bb2:4-3*4 | D3:6*2 Eb3*2'),
 ('overt','A','4/4','A2*4 | D3*2 C#3:6*2 | E3:4-3*4 | A2*4'),
 ('seventh','G','3/4','D3*3 | G2:7*3 | D3:4-3*3 | C3*1 E3*2'),
 ('edge','C','3/2','G2:4-3*6 | A2*2 E3*4 | C3*6'),
]
def config(case,seed,passes=5,instrument='organ',bpm=76):
    name,key,meter,text=case
    return dict(key=key,meter=meter,text=text,seed=seed,passes=passes,school='couperin',florid=1,style='air',timing='micro',closing='key',bpm=bpm,instrument=instrument)

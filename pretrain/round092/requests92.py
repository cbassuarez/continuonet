"""Frozen original phrases, an overlap control and two independent seed blocks."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def sha(p):return sha256(p.read_bytes()).hexdigest()
def cases(block):
    if block=='listening':
        root=L.parent/'round089'
        src=json.loads((D.parent/'round089/candidate.json').read_bytes())['source']
        takes=json.loads((root/('takes-'+src)/'source.json').read_bytes())['takes']
        for k,p in takes.items():yield k.split('source-r089-')[1],p['config']
        return
    if block not in ('early','later'):raise ValueError(block)
    keys=[('Dm','D3','G2','Bb2','A2','#'),('Cm','C3','F2','Ab2','G2','n'),
          ('Am','A2','D3','F3','E3','#'),('Gm','G2','C3','Eb3','D3','#')]
    if block=='later':
        keys=[('Bm','B2','E3','G3','F#3','#'),('Em','E3','A2','C3','B2','#'),
              ('F#m','F#2','B2','D3','C#3','#'),('Bbm','Bb2','Eb3','Gb3','F3','n')]
    meters=[('6/8',2,1),(4,2,2),(3,1,2),(2,1,1)]
    for j in range(384):
        key,home,sub,sixth,fifth,sign=keys[j%4]
        meter,d,e=meters[(j//4)%4]
        style=('air','sicilienne','chaconne','passacaille')[(j//16)%4]
        school=('couperin','diruta','santamaria','continuo')[(j//64+j%4+(j//16)%2)%4]
        i=j//16 + j%4 + (j//4)%4
        if i%2:sign=''
        body=f'{home}*{d} {sub}*{e} | {sixth}:6*{d} {fifth}:85{sign}3*{e}'
        if (j//16)%3==1:body=f'{home}*{d} {sub}*{e} | {home}*{d} {sub}*{e}'
        instrument='organ'if i%5==2 else'harpsichord'
        seed=(921200 if block=='early'else 925300)+j
        cfg=dict(text=body,seed=seed,school=school,instrument=instrument,timing='micro',key=key,meter=meter,
                 passes=1,bpm=(62,76,81,94,105)[(i+j//64)%5],style=style,florid=1,closing='key')
        if (j//16)%3==2:cfg['finish']=f'{home}*{d+e}'
        yield str(seed),cfg
def frozen():
    return dict(source=sha(Path(__file__)),plan=sha(D/'PLAN.md'),
        cases={k:dict(cases(k))for k in ('listening','early','later')})
def check(block):
    d=json.loads((D/'requests.json').read_bytes())
    assert d==frozen()
    return d['cases'][block]
if __name__=='__main__':
    path=D/'requests.json'
    if not path.exists():path.write_text(json.dumps(frozen(),indent=1)+'\n')
    for k in ('listening','early','later'):print(k,len(check(k)))
    print(sha(path))

"""Enrichment for short returns against a moving support. Keep every request."""
from pathlib import Path
import sys,json,gzip
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture92 as capture
from requests92 import D,L,sha
from capture92 import run,pan
TONES=[
    ('Cm','C3','F2','Ab2','G2','n'),('Dm','D3','G2','Bb2','A2','#'),
    ('Gm','G2','C3','Eb3','D3','#'),('Bm','B2','E3','G3','F#3','#'),
    ('Em','E3','A2','C3','B2','#'),('Am','A2','D3','F3','E3','#')]
def requests(n=2592):
    for j in range(n):
        key,home,sub,six,fifth,mark=TONES[j%6]
        meter,d,e=[('6/8',2,1),(2,1,1),(3,2,1)][j//6%3]
        bpm=[66,73,81,88,95,106][j//18%6]
        alt=j//108
        if alt%2:mark=''
        school='continuo'if alt%4==3 else'couperin'
        closing=f'{six}:63*{d} {fifth}:85{mark}3*{e}'
        if alt%6==3:closing=f'{home}*{d} {sub}*{e}'
        yield dict(text=f'{home}*{d} {sub}*{e} | {closing}',seed=926000+j,key=key,
            school=school,instrument='organ' if (j+alt)%9==4 else'harpsichord',timing='micro',
            meter=meter,passes=1,bpm=bpm,style=('air','chaconne','sicilienne','passacaille')[alt//6],
            florid=1,closing='key')

def file(v):return L/(v+'-dense.json.gz')
def plan():
    return dict(panel=pan.fp(list(requests())),source=sha(Path(__file__)),method=sha(D/'capture92.py'),
                  criteria=sha(D/'FIT.md'))
def read(v):
    z=json.loads(gzip.decompress(file(v).read_bytes()))
    assert z['design']==plan()and json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']==z['player']
    assert list(map(int,z['rows']))==[r['seed']for r in requests()]
    return z['rows']

def collect(v):
    design=plan()
    fp=D/'dense.json'
    if fp.exists():assert json.loads(fp.read_bytes())==design
    else:fp.write_text(json.dumps(design,indent=1)+'\n')
    spec=run.init(v)
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    rows={};status=Counter()
    for j,c in enumerate(requests()):
        p=capture.measure(c)
        status['jobs']+=1
        status['refused']+='refused'in p
        for s in p.get('segments',()):
            h=s.get('small')
            if h:
                status['small']+=1
                status['over']+=h['interleaved']
                status['close']+=h['interleaved']and h['clear']<60
            status['adjusted']+='room92'in s
        rows[str(c['seed'])]=p
        if j%216==215:print(v,status,flush=True)
    run.write(file(v),dict(design=design,player=spec['after_sha256'],rows=rows))
if __name__=='__main__':collect(sys.argv[1])

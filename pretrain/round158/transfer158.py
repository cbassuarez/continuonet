"""New exercises and full natural-rate draws. No rolls forced outside the named panel."""
from pathlib import Path
from collections import Counter
import sys,gzip,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round155'),str(P/'round153')]
from exercises153 import section_seeds
from audit153 import capture,run,digest
from compare155 import pairs,report
BANK=[
 ('gate','F','3/4','chaconne','F3*3 | C3*3 | D3*3 | A2*3 | Bb2*3 | G3*3 | C3*3 | F2*3'),
 ('shoulder','Bb','4/4','air','Bb2*4 | D3:6*4 | Eb3*8 | C3*4 | F3*4 | G3*2 Eb3*2 | F3*2 Bb2*2'),
 ('vault','Em','3/2','sarabande','E3*6 | F#3:6*3 G3*3 | A2*6 | D3*6 | B2:6*3 C3*3 | A2*3 B2:#*3 | E3*6'),
 ('return','D','6/8','sicilienne','D3*3 | F#3:6*3 | G3*6 | E3*3 | A2*3 | G2*3 | A2*3 | D3*3'),
 ('steps','Am','3/4','passacaille','A2*3 | E3:#*3 | F3*3 | G3*3 | C3*3 | D3*3 | E3:#*3 | A2*3'),
 ('glide','Gm','2/2','air','G2*4 | C3*4 | F3*4 | Bb2*4 | Eb3*4 | C3*4 | D3:#*4 | G2*4'),
 ('distant','C','12/8','sicilienne','C3*6 | F2*6 | G2*6 | A2*3 B2:6*3 | C3*6 | F3*3 G3*3 | C3*6'),
 ('twice','Dm','3/4','passacaille','D3*3 | C3*3 | Bb2*3 | A2:#*3 | G2*6 | Bb2*3 | C3*3 | A2:#*3 | D3*3'),
 ('brief','A','2/4','air','A2*2 | E3*2 | C#3:6*2 | D3*2 | E3*2 | F#3*2 | B2*2 | E3*2 | A2*2'),
 ('wide','C','4/4','toccata','C3*4 | D3*8 | E3:6*4 | F3*12 | G3*4 | E3:6*2 F3*2 | G2*4 | C3*4')
]

def jobs(group):
    for i,(name,key,meter,style,text)in enumerate(BANK):
        def make(seed,bpm,level=1.,instrument='harpsichord',**kw):
            return dict(seed=seed,key=key,meter=meter,style=style,text=text,florid=level,bpm=bpm,
                      school=['santamaria','continuo','couperin','diruta'][(seed+i)%4],timing='micro',
                      instrument=instrument,closing='key',passes=1,**kw)
        if group=='new':
            for mode,j,s in section_seeds(540100+1900*i,3):
                yield f'{name}-{mode}-{j}',make(s,(49,72,103)[j])
        elif group=='natural':
            for j in range(32):
                yield f'{name}-{j}',make(563000+32*i+j,(52,91,66,84)[j%4],(.75,1.,1.,1.)[(j//4)%4])
        elif group=='named':
            for j,m in enumerate(['wave','circle','fan','arc']):
                yield f'{name}-{m}',make(565000+12*i+j,59,
                        stroke=dict(mode=m,event=0,count=3))
            yield f'{name}-off',make(565000+12*i+4,54,0.)
            yield f'{name}-organ',make(565000+12*i+5,57,1.,'organ')
        else:raise ValueError(group)

def path(v,tag):return L/f'transfer-{v}-{tag}.json.gz'
def spec(v):return json.loads((P/f'round{v}/candidate.json').read_bytes())['after_sha256']

def record(v):
    archive=run.init(v)
    assert archive['after_sha256']==spec(v)
    for tag in ('new','natural','named'):
        data=list(jobs(tag));rows={}
        for n,c in data:
            try:rows[n]=capture(c)
            except Exception:
                print(n,c,flush=True)
                raise
            if len(rows)%20==0:print(tag,v,len(rows),Counter(x.get('mode','failed')for x in rows.values()),flush=True)
        run.write(path(v,tag),dict(archive=spec(v),requests=digest(data),rows=rows))
def collect(v,tag):
    a=json.loads(gzip.decompress(path(v,tag).read_bytes()))
    assert a['archive']==spec(v) and a['requests']==digest(list(jobs(tag)))
    return a['rows']

def score():
    assert spec('158')in (D/'TRANSFER.md').read_text()
    result={}
    for tag in ('new','natural','named'):
        print(tag)
        a,b=(collect(v,tag)for v in ('152','158'))
        z=pairs(a,b,strict=False)
        result[tag]=z
        report(z)
        if z['errors']:print(list(z['errors'].items())[:10])
        if tag=='named':
            for n,c in jobs(tag):
                if 'stroke'not in c:assert a[n]==b[n]
        assert len(a)==len(b)=={'new':120,'natural':320,'named':60}[tag]
    return result
if __name__=='__main__':
    v=sys.argv[1]
    if v=='compare':
        doc=score()
        if '--write'in sys.argv:(D/'transfer.json').write_text(json.dumps(doc,indent=1,sort_keys=True)+'\n')
        assert not any(z['errors']for z in doc.values())
    else:record(v)

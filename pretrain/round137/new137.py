"""Separate harmonic contexts and durations. Keep seeds, priors and every refusal."""
from pathlib import Path
from time import perf_counter_ns
from hashlib import sha256
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round129'))
from check129 import inspect,run,BASE,verify

# Each entry is a different synthetic bass and its actual lookahead. No recordings.
PHRASES=[
 ('C','4/4','C3*2 A2 D3:6 | G2*2 E3:6*2 | A2 D3 G2*2','F3 C3:9-8*3','E3:6 F3 G2*2 | A2 D3 G2 C3 | C3*4'),
 ('C','4/4','E3:6*2 F3*2 | D3*2 G2:7*2 | C3*4','E3:6*3 G2:4-3','A2*2 D3*2 | G2*2 C3*2'),
 ('Dm','4/4','D3*3 C3:6 | Bb2*2 A2:#*2 | G2*2 F3:6*2','G2*2 A2:7-6*2','D3*3 E3:6 | F3*2 G2*2 | A2:#*2 D3*2'),
 ('Cm','4/4','C3*2 F3*2 | Ab2:763*2 G2:85n3*2 | C3*4','Bb2*2 F3:4-3*2','Ab2*3 G2:# | F3 G2:# C3*2'),
 ('F','4/4','F3*2 C3*2 | A2:6 Bb2 C3*2 | D3:6 C3 Bb2*2','G2*2 C3:9-8*2','A2:6 Bb2 C3*2 | C3:7*2 F3*2'),
 ('G','3/4','G2 B2:6 C3 | A2*2 D3 | G2*3','E3:6 D3:4-3*2','B2:6*2 C3 | A2 D3:7 G2 | G2*3'),
 ('Am','3/4','A2*3 | D3 F3:6 E3:# | C3:6 D3*2 | G2*3','C3*2 D3:7-6','F3:6 D3 E3:# | A2*3'),
 ('Em','3/4','E3*2 F#3:6 | G3:6 C3 D3 | E3*3','A2 B2:4-3*2','G2 A2 B2:# | E3*3'),
 ('D','6/8','D3*1.5 A2*1.5 | B2 C#3:6 D3 | G2*1.5 A2*1.5','E3*1.5 D3:9-8*1.5','F#3:6*1.5 G2*1.5 | E3 A2:7 D3 | D3*3'),
 ('C','6/8','C3*1.5 D3*1.5 | E3:6*1.5 F3*1.5 | A2 D3 G2','A2*1.5 F3:6-5*1.5','E3:6*1.5 D3*1.5 | G2*1.5 C3*1.5'),
 ('F','3/2','A2:6*2 Bb2*2 C3*2 | D3*3 G2*3 | C3*2 D3*4','F3*3 C3:4-3*3','Bb2*2 G2*2 C3:7*2 | F3*6'),
 ('Dm','3/2','D3*4 A2*2 | Bb2*2 C3*2 D3*2 | G2*2 A2:#*4','Bb2*4 D3:6-5*2','C3*2 F3*4 | G2*2 A2:#*2 D3*2'),
 ('Cm','3/4','C3*3 | Bb2:6*3 | Ab2:6*3 | G2:#*3','Ab2:763*2 G2:85n3','C3*2 Bb2 | Ab2:6 G2:# C3 | C3*3'),
 ('Cm','3/4','C3*2 G2 | Ab2*3 | Eb3:6*3','Ab2:763*2 G2:853','F3*2 Eb3:6 | D3:6 G2 C3 | C3*3'),
 ('G','4/4','G2*2 A2*2 | B2:6 C3 D3*2 | E3*2 C3*2','A2*2 D3:5-6*2','B2:6*2 C3 D3 | G2*4'),
 ('F','3/4','F3*2 C3 | D3*2 G2 | A2:6*3','Bb2 C3:7*2','F3*2 D3 | Bb2 C3 F3 | F3*3')]

def cases():
    for n,(key,meter,prev,start,tail) in enumerate(PHRASES):
        for j in range(8):
            model=dict(BASE,key=key,meter=meter,bpm=(48,61,74,82,103,126,58,93)[j],
                       style=('air','unspecified','sarabande','air','unspecified','air','air','unspecified')[j],
                       school=('diruta','couperin','santamaria','continuo')[(n+j)%4],
                       florid=(.75,.5,.25,1.,.75,1.,.5,.25)[j],
                       instrument='organ'if j in (1,4)else 'harpsichord')
            seed=43581+1097*n+13*j
            count=len(prev.replace('|',' ').split())
            first=dict(model,text=prev,finish=start,seed=seed,continuation=dict(after=None,keep=count))
            second=dict(model,text=start+' | '+tail,seed=seed+4061)
            yield f'{n:02d}-{j}',first,second

def capture(v):
    spec=run.init(v)
    import reader
    out={}
    for k,a,b in cases():
        try:prior=reader.chains(**a)
        except ValueError as err:
            out[k]=dict(prior=str(err)[-220:]);continue
        verify(prior,a)
        second=dict(b,continuation=dict(after=prior['round024']['join29']['after'],keep=None))
        start=perf_counter_ns()
        result=inspect(second)
        elapsed=round((perf_counter_ns()-start)*1.e-6,2)
        out[k]=dict(result,elapsed=elapsed)
    print(v,len(out),Counter('prior'if 'prior'in r else 'failed'if 'failed'in r else 'ok'for r in out.values()))
    run.write(L/f'{v}-new.json.gz',dict(checkpoint=spec['checkpoint'],inputs=sha256(json.dumps(list(cases())).encode()).hexdigest(),rows=out))
if __name__=='__main__':capture(sys.argv[1])

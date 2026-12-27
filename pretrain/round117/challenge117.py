"""New openings, rates and signatures after the retake rule was fixed."""
import sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from pedals117 import run,audit,save

def cases():
    for i,(key,root,tail)in enumerate([('Bb','Bb2','Eb3 F3 Bb2'),('A','A2','D3 E3 A2'),
                                     ('Gm','G2','C3 D3:# G2'),('Bm','B2','E3 F#3:# B2')]):
        for j,(sig,width,pace,style)in enumerate([('3/8',.5,130,'passepied'),('3/4',3,79,'menuet'),
                ('2/2',4,107,'bourree'),('3/2',6,64,'air'),('6/8',3,75,'sicilienne'),('12/8',6,86,'gigue')]):
            group=3 if sig=='3/8' else 1
            unit=' '.join([root+'*'+str(width)]*group)
            opening=' | '.join([unit]*(6//group))
            ending=' '.join(s+'*'+str(width if width<1 else 1.5) for s in tail.split())
            for k,(region,amount) in enumerate([('couperin',.75),('diruta',.25),('couperin',.75)]):
                yield f'{i}-{j}-{k}',dict(text=opening+' | '+ending,key=key,meter=sig,passes=1,
                    school=region,seed=345155+100*i+10*j+(k%2),bpm=pace+i*2,style=style,
                    instrument='organ'if k==2 else'harpsichord',florid=amount,timing='micro',closing='key')

def exercise(v):
    spec=run.init(v)
    import reader
    rows={}
    for name,c in cases():
        try:p=reader.chains(**c)
        except (ValueError,reader.NoReading)as error:
            rows[name]=dict(failed=type(error).__name__,reason=str(error)[:120])
            print(name,rows[name],flush=True)
        else:rows[name]=audit(p,c,6)
    print(v,len(rows),sum(bool(q.get('renewals'))for q in rows.values()))
    save(D/('extra'+v+'.json'),dict(checkpoint=spec['checkpoint'],cases=rows))
if __name__=='__main__':exercise(sys.argv[1])

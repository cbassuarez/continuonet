"""Original anacruses read by the ordinary, unprompted player."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round104'))
from panel104 import run,verify,reading,save,continued,adapter

def scores():
    def example(text,meter,bpm,style,seed):
        return dict(text=text,key='C',meter=meter,bpm=bpm,instrument='harpsichord',seed=seed,
                    school='continuo',style=style,timing='auto',closing='key',passes=1,florid=1.)
    c=example("G2*1 | C3*2 F3*1 G2*1 | C3*3","2/2",104,"bourree",71144)
    yield 'quarter',c
    yield 'eighth',example("G2*0.5 | C3*1.5 A2*1.5 | F2*1 D3*0.5 G2*1.5 | C3*2.5","6/8",66,"sicilienne",73560)
    yield 'triple',example("G2*1 | C3*1 D3*1 E3:6*1 | F3*1 D3*1 G2*1 | C3*2","3/4",92,"menuet",77174)
    yield 'control',dict(c,text=c['text'].replace(' | ',' '))

def collect(v):
    spec=run.init(v)
    import reader
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for label,c in scores():
        p=reader.chains(**c)
        proof=verify(p,c)
        take=dict(reading(p),rounds=c['passes'])
        ident='source-r115-'+label
        beats=[s['beat']for s in p['structure']]
        assert take['bass'][0]==0 and p['length']==sum(d for _,_,d,_ in p['bass'])
        bank['takes'][ident]=dict(config=c,take=take)
        report['cases'][ident]=dict(label=label,ordinary=True,seed=c['seed'],events=proof['bass'],
            instrument=c['instrument'],contacts=proof['contacts'],sha256=proof['midi'],seconds=take['length'],
            beats=beats,witness=[n for n in take['notes']if n[1]<take['bass'][2]])
        print(v,label,beats,proof['midi'][:10],proof['contacts'],flush=True)
    folder=L/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='115' else 'before.json'),report)

if __name__=='__main__':collect(sys.argv[1])

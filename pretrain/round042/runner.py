"""Fixed comparison in independent processes so each reader uses its own models."""
from pathlib import Path
import sys,json,os,time
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round042'
sys.path.insert(0,str(D))
from panel import cases

def init(path):
    player=Path(path).resolve()
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    return reader

def execute(path,label):
    reader=init(path)
    import keyaudit,substitution15
    if label not in ('parent','full'):
        from r042 import memory42 as mem
        original=mem.correction
        mem.correction=lambda xs,lag: mem.net.score(xs,lag,label)
    with (L/(label+'.jsonl')).open('w') as out:
        for i,cfg in cases():
            start=time.perf_counter()
            row=dict(line=i,seed=cfg['seed'],instrument=cfg['instrument'])
            try:
                p=reader.chains(**cfg)
            except reader.NoReading:
                row['failed']=True
            else:
                data=reader.verified24(p)
                notes,tempo,ppq=keyaudit.decode(data)
                assert keyaudit.scan(notes,tempo,ppq)['passed']
                assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
                trace=p['round024']
                row.update(sha=trace['sha256'],memory=trace.get('memory42'),events=len(p['bass']),
                           notes=len(notes),approaches=[r.get('faults',[]) for r in trace['details'].get('approaches',[])])
            row['ms']=round(1000*(time.perf_counter()-start),3)
            print(json.dumps(row,default=lambda v:v.item()),file=out,flush=True)
if __name__=='__main__':execute(*sys.argv[1:])

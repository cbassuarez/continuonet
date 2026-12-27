"""New original textures and a paired transposition of the harmonic exercise."""
from panel import HERE,panel,sha256,json,SCORES
SCORES[:]=[
 ('step','Bb','2/4',89,'Bb2 D3:6 | Eb3 C3:6 | F2*2','Bb2*2'),
 ('swing','Em','6/8',81,'E3*1.5 C3:6*1.5 | A2*1.5 B2:#*1.5','E3*3'),
 ('reach','C','4/4',74,'E3:6 F3*2 D3:6 | G2*2 G2:7*2','C3*4'),
 ('fall','Am','3/4',93,'A3*2 G3:6 | F3:6*2 D3 | B2:6 E3:#*2','A2*3'),
 ('major','Gm','3/4',84,'G2 Bb2:6*2 | Eb3:763*1.5 D3:85#3*1.5','G2*3'),
 ('minor','Gm','3/4',84,'G2 Bb2:6*2 | Eb3:763*1.5 D3:853*1.5','G2*3')]
if __name__=='__main__':
    f=dict(cases=list(panel()),inputs={n:sha256((HERE/n).read_bytes()).hexdigest()
               for n in ('PLAN.md','REFINEMENT.md','panel.py','confirm.py')})
    for case in f['cases']:
        for job in case['jobs']:
            job['seed']+=5000
    (HERE/'confirm.json').write_text(json.dumps(f,indent=1)+'\n')

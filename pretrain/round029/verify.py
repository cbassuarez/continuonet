"""New original textures and a paired transposition of the harmonic exercise."""
from panel import HERE,panel,sha256,json,SCORES
SCORES[:]=[
 ('arch','F','2/4',80,'F2 A2:6 | Bb2 G2:6 | A2:6 C3','F3*2'),
 ('skip','Dm','6/8',82,'D3*1.5 Bb2:6*1.5 | G2 E2:6*0.5 A2:#*1.5','D3*3'),
 ('turn','G','4/4',72,'B2:6*2 C3*2 | A2 D3*2 D3:7','G2*4'),
 ('climb','Cm','3/4',85,'C3*2 D3:6 | Eb3:6*2 F3 | D3:6 G2:n*2','C3*3'),
 ('major','Em','4/4',91,'E3*2 C3:6 A2 | C3:763*2 B2:85#3*2','E3*4'),
 ('minor','Em','4/4',91,'E3*2 C3:6 A2 | C3:763*2 B2:853*2','E3*4')]
if __name__=='__main__':
    f=dict(cases=list(panel()),inputs={n:sha256((HERE/n).read_bytes()).hexdigest()
               for n in ('PLAN.md','REFINEMENT.md','panel.py','REFINE2.md','verify.py')})
    for case in f['cases']:
        for job in case['jobs']:
            job['seed']+=9000
    (HERE/'verify.json').write_text(json.dumps(f,indent=1)+'\n')

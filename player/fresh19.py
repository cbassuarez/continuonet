"""Final transfer pass on new bass prompts after locking the weights."""
from concurrent.futures import ProcessPoolExecutor
import assess19 as a
import json,hashlib
from pathlib import Path
from collections import Counter
cases={
    'rise':dict(key='Bb',meter=4,text='Bb2:53*2 C3:6 D3:6 | Eb3:6 F3:6 G3:6 A3:6 | Bb3:53*2 F3:7*2 | Bb2:53*4',bpm=96),
    'fall':dict(key='D',meter=4,text='D3:53*2 C#3:6 B2:6 | A2:6 G2:6 F#2:6 E2:6 | A2:4-3*2 D3:53*2',bpm=74),
    'single':dict(key='Gm',meter=3,text='G2:53 A2:6 Bb2:6 | C3:6 D3:#3 G2:53',bpm=80),
    'arc':dict(key='F',meter='3/2',text='F2:53*2 G2:6*2 A2:6*2 | Bb2:6*2 A2:6*2 G2:6*2 | F2:53*2 C3:4-3*4 | F2:53*6',bpm=120),
    'return':dict(key='Am',meter=3,text='A3:53*3 | G3:6 F3:6 E3:6 | D3:6 E3:6 F3:6 | E3:#3*3',passes=6,finish='A2:53*3',bpm=94),
    'singles':dict(key='G',meter=3,text='G2:53 A2:6 B2:6 | C3:53 D3:6 E3:6 | C3:53 A2:6 D3:7',passes=4,finish='G2:53*3',bpm=95)}
def task(job):
    a.NEW.update(cases)
    return a.test(job)
def main():
    models=['hands','rules19','continuo']
    jobs=[(k,seed,v)for k in cases for seed in range(29770,29778) for v in models]
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(task,jobs))
    failures=[x for x in rows if 'failed'in x]
    bad={(x['name'],x['seed'])for x in failures}
    print('failures',len(failures),failures[:1]);summary={}
    for mode in models:
        totals=Counter()
        for x in rows:
            if x['mode']==mode and (x['name'],x['seed'])not in bad:totals.update(x['audit'])
        summary[mode]=dict(totals,n=len(cases)*8-len(bad))
    print(summary)
    doc=dict(model_sha256=hashlib.sha256(Path('models/sixth19.json').read_bytes()).hexdigest(),cases=cases,failures=failures,totals=summary,rows=rows)
    Path('results/fresh19.json').write_text(json.dumps(doc,indent=1))
if __name__=='__main__':main()

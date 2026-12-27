"""Brute-force regression on short examples including silent substitutions."""
from itertools import product
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frozen as f


def main():
    f.c.enter()
    import keyaudit,substitution15
    code=f.proposal_code()
    tasks=list(f.jobs())
    index=json.loads((f.OUT/'index.json').read_bytes())['results']
    raw=(f.OUT/'fixed.json').read_bytes()
    report=json.loads((f.HERE/'fixed.json').read_bytes())
    assert f.t.sha(raw)==report['trace']
    assert f.t.sha((f.HERE/'fixed.csv').read_bytes())==report['table']
    rows=json.loads(raw)['rows']
    assert len(rows)==report['all']['proposals']
    choose=[next(r for r in rows if select(r)) for select in (
        lambda r:r['old_transfer'],
        lambda r:r['strikes']==3 and not r['transfers'] and r['counts']['principal'],
        lambda r:r['strikes']==3 and r['transfers'] and r['counts']['free_adjacent'],
        lambda r:r['strikes']==5 and not r['transfers'] and r['counts']['free'])]
    n=0
    for row in choose:
        k=next(i for i,r in enumerate(index) if r['path']==row['file'])
        pair=f.own.collect(index[k],tasks[k])
        p=pair['final']
        g,r=code.proposals(pair['source'],p,[])[row['proposal']]
        assert (g.slot,r['role'])==(row['slot'],row['role'])
        replace=(*code.ticks(g.moving[r['role']]),g.moving[r['role']]['m'],2)
        notes,tempo,ppq=keyaudit.decode(pair['final_midi'])
        notes.remove(replace)
        locked=[a for a in p['fingering']['assignments'] if code.contact(a)!=replace]
        new=sorted(notes+[(x,y,m,2) for x,y,m in r['notes']])
        assert keyaudit.scan(new,tempo,ppq)['passed']
        passing=[]
        for path in product(range(1,6),repeat=len(r['notes'])):
            n+=1
            trial=locked+[dict(tick=x,end=y,pitch=m,track=2,hand='R',finger=h)
                          for (x,y,m),h in zip(r['notes'],path,strict=True)]
            if substitution15.verify(new,tempo,ppq,trial):
                passing.append(list(path))
        assert passing==row['paths']
        print(row['file'],g.slot,r['role'],len(passing),'of',5**len(r['notes']))
    print(n,'complete checks agree')


if __name__=='__main__':
    main()

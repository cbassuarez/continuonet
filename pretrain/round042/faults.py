"""Diagnose inherited retained-seventh misses with the same written request and no earlier hand."""
import json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from runner import init,cases,L
def trial(path):
    reader=init(path)
    from r029 import join29
    import keyaudit
    results=[]
    for (i,c),row in zip(cases(),map(json.loads,(L/'full.jsonl').read_text().splitlines()),strict=True):
        if not any(row['approaches']):continue
        p=reader.chains(**c)
        before=p['round024']
        assert before['sha256']==row['sha']
        bad=[s for s in before['details']['approaches'] if s['faults']]
        target=min(s['start'] for s in bad)
        out=dict(line=i,seed=c['seed'],original=before['sha256'],defects=[s['faults'] for s in bad],
                 search=before.get('ground28'))
        results.append(out)
        try:q=reader.chains(**c,continuation={})
        except reader.NoReading:
            out.update(mode='declined')
            continue
        join=q['round024']['join29']
        join29.complete(q,join29.sevenths(q,None),q['fingering']['assignments'])
        old,take=[keyaudit.decode(reader.verified42(v)) for v in (p,q)]
        def equal(rule):
            a,b=([r for r in v['fingering']['assignments'] if rule(r)] for v in (p,q))
            return a==b
        out.update(mode=join['mode'],clock=old[1:]==take[1:],lower=equal(lambda r:r['track']!=2),
            earlier=equal(lambda r:r['tick']<target),difference=len(take[0])-len(old[0]),
            registration=p['registration']==q['registration'],transport=join['source'])
    print([(r['seed'],r['mode'],r.get('clock'),r.get('lower'),r.get('earlier'),r.get('difference')) for r in results])
    (D/'faults.json').write_text(json.dumps(results,indent=1)+'\n')
if __name__=='__main__':trial(sys.argv[1])

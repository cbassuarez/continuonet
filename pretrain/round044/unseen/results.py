"""Compare written joins and actual, ranked two-note motions of both readings."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,DATA,ARCHIVES,jobs,sha,FROZEN,PINS
import audit,compare,collateral


def read(rel):
    path=DATA/(Path(rel).name+'.json')
    data=json.loads(path.read_bytes())
    assert data['archive']==ARCHIVES[rel] and data['frozen']==FROZEN
    assert data['method']==PINS['capture.py'] and data['driver']==sha((HERE/'run.py').read_bytes())
    rows=[]
    for (idx,cfg,design),p in zip(jobs(),data['results'],strict=True):
        assert p['index']==idx
        r=dict(index=idx,status=p['status'],design=cfg['design'],degree=cfg['degree'],
               instrument=cfg['cfg']['instrument'],passes=cfg['cfg']['passes'],joins=[],ok=False)
        if p['status']=='played':
            assert audit.fp(p['rows'])==p['fingers']
            joins=[audit.join(cfg,design,p,i) for i in design['approaches']]
            known=p['recognized']==design['approaches']
            native=p['complete'] is True
            ok=known and native and all(j['ok'] for j in joins)
            r.update(joins=joins,native=native,known=known,ok=ok,
                     clean=not p['parallels'] and not p['unprepared'] and not p['physical']['missing']
                           and not p['physical']['unresolved_exact'],
                     right=sum(n['track']==2 for n in p['rows']),
                     marks=sorted(collateral.marks(p)),end_missing=collateral.terminal(p))
        else:r.update(reason=p.get('reason',p.get('error')),marks=[])
        rows.append(r)
    return rows,data['results'],sha(path.read_bytes())


def stats(rows):
    result=audit.totals(rows)
    result.update(motions=Counter(m[0] for r in rows for m in r['marks']),
                  errors={r['index']:r['reason'] for r in rows if r['status']!='played'},
                  final_probe_missing={r['index']:r['end_missing'] for r in rows if r.get('end_missing')},
                  whole_at_80ms=sum(r['ok'] and all(j['ms80'] for j in r['joins']) for r in rows),
                  failures=[dict(index=r['index'],slot=j['slot'],native=j['native'],issues=j['issues'])
                            for r in rows for j in r['joins'] if not j['ok']])
    return result


def main():
    (a,p,h),(b,q,k)=[read(rel) for rel in ARCHIVES]
    pairs=[]
    marks=[]
    for old,new,x,y in zip(a,b,p,q,strict=True):
        if x['status']==y['status']=='played':pairs.append(compare.changes(x,y,old,new))
        left,right=set(old['marks']),set(new['marks'])
        marks.append(dict(index=old['index'],kept=len(left&right),lost=sorted(left-right),added=sorted(right-left)))
    changed=[r for r in pairs if not r['same']]
    counts=dict(compared=len(pairs),same=len(pairs)-len(changed),
                kept=sum(r['kept'] for r in marks),lost=sum(len(r['lost']) for r in marks),
                added=sum(len(r['added']) for r in marks),changes=[r for r in marks if r['lost'] or r['added']])
    result=dict(pins=dict(archives=ARCHIVES,captures=[h,k],driver=sha((HERE/'run.py').read_bytes()),
                analysis=sha(Path(__file__).read_bytes()),dependencies=PINS,frozen=FROZEN),
                r042=stats(a),r044=stats(b),motion_comparison=counts,
                already_complete=compare.summary([r for r in pairs if r['was_complete']]),
                initially_incomplete=compare.summary([r for r in pairs if not r['was_complete']]),
                differences=compare.summary(changed),details=changed)
    (DATA/'comparisons.json').write_text(json.dumps(dict(initial=a,current=b,pairs=pairs,marks=marks),sort_keys=True)+'\n')
    (HERE/'results.json').write_text(json.dumps(result,indent=1)+'\n')
    for key in ('r042','r044','motion_comparison','differences'):print(key,result[key])
    for r in changed:print(r['index'],r['mode'],r['clock'],r['right'])


if __name__=='__main__':main()

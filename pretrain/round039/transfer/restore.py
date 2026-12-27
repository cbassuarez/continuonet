"""Post hoc only. Try the existing explicit restore on all nine newly corrected readings."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,ROOT,LOCAL,PINS,jobs,init,checked,digest,encode,fp
from audit39 import inspect,load

INDICES=[9,13,37,61,77,82,85,86,87]


def measure(item):
    import reader,keyaudit,substitution15,mr09
    from r024.physical.physical24 import analyze
    from r029 import join29
    try:
        p=reader.chains(**item['cfg'])
    except reader.NoReading as exc:
        return dict(status='declined',reason=str(exc))
    tr=p['round024']
    midi=reader.verified24(p)
    raw=keyaudit.decode(midi)
    notes,tempo,ppq=raw
    rows=p['fingering']['assignments']
    assert ppq==960 and digest(midi)==tr['sha256']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert notes==sorted((round(n['on']*ppq),round(n['end']*ppq),n['m'],
                         0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    summary=analyze(p,raw)['summary']
    try:
        join29.complete(p,join29.sevenths(p,None),rows)
        complete=True
    except (ValueError,AssertionError) as exc:complete=str(exc)
    assert reader.verified24(p)==midi
    return dict(status='played',answer=tr['answer38'],model=tr['model'],midi=digest(midi),fingers=fp(rows),assignments=rows,
                clock=tempo,notes=notes,actions=p['actions'],structure=p['structure'],
                score={k:p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')},
                ground=tr.get('ground28',{}),details=tr['details']['approaches'],omit=tr['omit'],
                complete=complete,unresolved=summary['unresolved_exact'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'])


def trial(payload):
    k,job=payload
    return dict(index=k,**measure(job))


def check(k,job,a,b,q):
    x=inspect(job,a)
    y=inspect(job,b)
    z=inspect(job,q)
    log=q['answer']
    assert q['status']=='played' and z['complete'] and z['native'] is True
    assert b['ground']['continued39']==q['ground']['continued39']
    assert not any(q[k] for k in ('unresolved','parallels','unprepared'))
    assert all(not row['faults'] for row in q['details'])
    for key in ('structure','clock','score','omit'):assert b[key]==q[key]
    assert [r for r in b['actions'] if r['hand']!='R']==[r for r in q['actions'] if r['hand']!='R']
    assert all(all(r[k]==s[k] for k in ('held','issues','approach_probe','target_probe','mode'))
               for r,s in zip(y['joins'],z['joins'],strict=True))
    h=b['ground']['continued39']
    def keys(piece):return {(n['tick'],n['end'],n['pitch'],n['track']):n for n in piece['assignments']}
    key=(h['tick'],h['end'],h['pitch'],2)
    left,right=keys(b),keys(q)
    assert left[key]==right[key] and left[key]['finger']==h['finger'] and 'transfer' not in left[key]
    assert log['reference']==y['midi'] and log['sha256']==z['midi'] and log['requested']=='restore'
    played=log['status']=='played'
    assert played==(y['midi']!=z['midi'])==(y['fingers']!=z['fingers'])
    slot=log.get('slot')
    if played:
        assert slot in [v['slot'] for v in q['ground']['displaced']]
        source,=left.keys()-right.keys()
        extra=sorted(right.keys()-left.keys())
        assert len(extra)==3 and [list(t[:3]) for t in extra]==log['route']['notes']
        assert all(t[3]==2 for t in extra)
        assert source==(extra[0][0],extra[-1][1],extra[0][2],2)
        assert extra[-1][2]==source[2]
        assert [right[t]['finger'] for t in extra]==[left[source]['finger']+n for n in (0,log['route']['direction'],0)]
        assert all(left[t]==right[t] for t in left.keys()&right.keys())
    else:
        assert log['status']=='declined' and b['assignments']==q['assignments'] and b['actions']==q['actions']
    return dict(index=k,status=log['status'],slot=slot,arrival=h['approach']+1,
                at_extension=slot==h['approach']+1,tagged=q['ground'].get('displaced',[]),
                attacks=[r['right'] for r in (x,y,z)],actual_delta=z['right']-y['right'],
                score_unchanged=True,held=True,complete=True,midi=z['midi'],fingers=z['fingers'],
                reasons=Counter(v['reason'] for v in log['attempts']+log['screen'] if v.get('reason')))


def main():
    panel,pin=jobs()
    raw=(LOCAL/'pairs.json').read_bytes()
    pairs=json.loads(raw)
    assert [r['index'] for r in pairs['results'] if r.get('proof')]==INDICES
    aa,bb=load(pin['panel'],dict(pairs['pins']))
    candidate=list(PINS)[-1]
    checked((ROOT/'local'/candidate).with_suffix('.zip'),PINS[candidate])
    payload=[(k,dict(panel[k],cfg=dict(panel[k]['cfg'],answer='restore'))) for k in INDICES]
    with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(candidate,)) as pool:
        answers=list(pool.map(trial,payload))
    blob=encode(answers)
    path=LOCAL/'restore.json'
    if path.exists():assert blob==path.read_bytes()
    else:path.write_bytes(blob)
    answers=json.loads(blob)
    results=[]
    for k,q in zip(INDICES,answers,strict=True):
        assert k==q['index']
        results.append(check(k,panel[k],aa[k],bb[k],q))
    counts=dict(total=len(results),played=sum(r['status']=='played' for r in results),
                at_extension=sum(r['at_extension'] for r in results),
                attacks=[sum(r['attacks'][j] for r in results) for j in range(3)])
    doc=dict(pins=dict(raw=digest(blob),pairs=digest(raw),script=digest(Path(__file__).read_bytes()),
                       method=digest((HERE/'capture.py').read_bytes()),verify=digest((HERE/'audit39.py').read_bytes())),
             counts=counts,results=results)
    (HERE/'restore.json').write_text(json.dumps(doc,indent=1)+'\n')
    print(counts)


if __name__=='__main__':main()

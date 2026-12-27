"""Aggregate known mechanical and musical checks without hiding either."""
from pathlib import Path
import sys,json
from collections import Counter
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capture
PLAYER,_=capture.load()


def rank(m):
    return all(m[k] for k in ('attack','guide','source_rank','target_rank','source_projection',
                               'target_projection','source_key')) and (m['role']=='bind' or m['source_guide'])


def summarize(rows):
    out=dict(requests=len(rows),modes=Counter(r.get('mode','refusal') for r in rows))
    rows=[r for r in rows if 'joined'in r]
    for which in ('reference','joined'):
        data=[r[which] for r in rows]
        count=Counter()
        motion=Counter()
        for r in data:
            required=r['boundary']['motions']
            test=all(rank(m) for m in required)
            lines=not r['boundary']['parallel']
            physical=r['keys'] and r['fingers']
            count.update(contacts=r['contacts'],transfers=r['transfers'],previous=r['previous'],
                         fingers=int(r['fingers']),keys=int(r['keys']),physical=int(physical),
                         pauses=int(r['pause_ms']>0),parallel=int(not lines),pledged=int(bool(required)),
                         movement=r['boundary']['total_motion'],sevenths=len(r['sevenths']),
                         missing_holds=sum(not n['held'] for n in r['sevenths']),
                         same_rank=sum(bool(n['same_rank']) for n in r['sevenths']),
                         trace_mismatch=sum(not n['agrees'] for n in r['sevenths']),
                         verified_motion_and_physical=int(test and lines and physical),
                         no_written_faults_and_verified=int(test and lines and physical and not any(
                             n['faults'] for n in r['sevenths'])))
            for m in required:
                motion.update([m['role']])
                motion.update(exact=int(rank(m)),all=1,target_attacks=int(m['attack']),
                              unambiguous=int(not m['ambiguous']),target_guide=int(m['guide']))
        out[which]=dict(counts=count,motions=motion,max_pause_ms=max([v['pause_ms'] for v in data] or [0]))
    delta=Counter()
    for r in rows:
        c=r['changed']
        delta.update(first_midi=int(r['first_changed']['midi']),midi=int(c['midi']),tempo=int(c['tempo']),
                     registration=int(c['registration']),grip=int(bool(c['grip'])),
                     later_grip=int(any(k>=2 for k in c['grip'])),unresolved=c['unresolved'],
                     parallel=len(c['parallels']),unprepared=len(c['unprepared']))
        for tag in ('bass','extra','right'):
            for k in ('pitch','tick','end','finger','absolute'):
                delta[tag+'_'+k]+=int(c[tag][k])
    out['incoming_changes']=delta
    return out


def main():
    source=capture.OUT/(PLAYER[:12]+'-audit.json')
    audit=capture.read(source)
    rows=audit['rows']
    assert len(rows)==38 and audit['player']==PLAYER
    alerts=[]
    cases=[]
    for r in rows:
        if 'failures' in r:
            alerts.append(r)
            continue
        a,b=r['reference'],r['joined']
        index=dict(index=r['index'],outgoing=r['seed'],incoming=r['incoming'])
        checks=[]
        if b['boundary']['parallel']:
            checks.append('parallel guides')
        if not (b['keys'] and b['fingers']):
            checks.append('unverified physical witness')
        if not all(rank(m) for m in b['boundary']['motions']):
            checks.append('unverified rank or contact')
        if r['changed']['unresolved'] or r['changed']['unprepared'] or r['changed']['parallels']:
            checks.append('internal motion')
        if checks:
            alerts.append(dict(index,issues=checks))
        for j,(x,y) in enumerate(zip(a['sevenths'],b['sevenths'],strict=True)):
            if x['faults'] or y['faults'] or not y['same_rank']:
                alerts.append(dict(index,occurrence=j+1,baseline=x['faults'],joined=y['faults']))
        if r['changed']['extra']['pitch']:
            alerts.append(dict(index,issue='additional left pitch or count'))
        cases.append(dict(index,mode=r['mode'],ms=b['pause_ms'],pledges=len(b['boundary']['motions']),
                     exact=sum(rank(m) for m in b['boundary']['motions']),
                     baseline_exact=sum(rank(m) for m in a['boundary']['motions']),
                     motion=[v['boundary']['total_motion'] for v in (a,b)],
                     baseline_physical=a['keys'] and a['fingers'],physical=b['keys'] and b['fingers'],
                     grip=r['changed']['grip'],tempo=r['changed']['tempo'],
                     bass=r['changed']['bass'],extra=r['changed']['extra']))
    report=dict(archive=PLAYER,lock=capture.LOCK,live=capture.LIVE,alerts=alerts,
                all=summarize(rows),panel=summarize(rows[:36]),page=summarize(rows[36:]),
                cases=cases,detailed_sha256=sha256(source.read_bytes()).hexdigest())
    print(report['alerts'],report['all'])
    (HERE/(PLAYER[:12]+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

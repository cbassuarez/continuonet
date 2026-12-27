"""One guarded request per entry in frozen.json. All source comparisons are in memory."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from designs import HERE,OLD,OUT,PLAYER,bindings,digest,save
FREEZE='ec3b9912759bff82b83cc8f4fee63f75d7b4e356e1bc519e11167fcecd51e858'
os.chdir(PLAYER)
sys.path[:0]=[str(PLAYER),str(OLD)]
import anticipate25 as api
from r024 import arrival24,ledger24
import reader,substitution15,keyaudit,legacy06,voice15


def current():
    return (arrival24.handle,voice15.Player.finger,voice15.Player.prepare,
            arrival24.voice11.Player.ending,arrival24.play.perform)


def assignments(p,cut):
    return [n.copy() for n in p['fingering']['assignments'] if n['track']!=2 or n['tick']<cut]


def event(p):
    t=p.get('round022',p.get('round024'))
    ends=[r for r in t['details']['approaches'] if r['slot']==len(p['structure'])-2 and
          r['family']=='retained-seventh']
    return ends[0] if len(ends)==1 else None


def performance(job):
    cfg=job['cfg']
    degree=job['degree']
    record={k:job[k] for k in ('name','mode','degree','group')}
    record.update(seed=cfg['seed'],instrument=cfg['instrument'])
    snap=[]
    original=current()
    def run(packet,respond):
        base,same=arrival24.initial(packet,respond)
        signature=ledger24.fingerprint(base)
        t=base['round022']
        audit=t.get('arrival24',{})
        row=event(base)
        record.update(original=t['sha256'],candidate=api.opportunity(base) is not None,
                      native=audit.get('declined','repair' if audit else 'ordinary'),
                      source_faults=None if row is None else row['faults'])
        if row:
            assert row['primary']==cfg['key'] and row['degree']==degree
        cut=row['start'] if row else 0
        data=legacy06.encode(base)
        assert sha256(data).hexdigest()==t['sha256']
        snapshot=(data,assignments(base,cut),ledger24.fingerprint(base['fingering']),
            base['registration'],base['bass'],base['counterpoint']['required_motion'],cut,
            base['structure'][:-1],same['config']['rh_options']['omit'])
        log=[]
        trial=api.plan(base,same,respond,report=log)
        assert ledger24.fingerprint(base)==signature
        assert bool(log)==record['candidate']
        if not row or not row['faults']:
            assert base is trial
        record['changed']=base is not trial
        if log and not record['changed']:
            record['reason']=log[0]['reason']
        snap.append(snapshot)
        return trial,same
    try:
        with patch.object(reader,'initial',run):
            try:
                p=reader.chains(**cfg)
            except reader.NoReading as exc:
                record['declined']=[e['stage'] for e in exc.args[1]]
                record['new_decline']=bool(snap)
                return record
    finally:
        assert original==current()
    (data,prior,fingerprint,registration,bass,motion,cut,voicings,omitted),=snap
    played=reader.verified24(p)
    record['result']=sha256(played).hexdigest()
    ledger=reader.performance(p)
    assert record['result']==ledger['midi']
    assert not ledger['summary']['physical']['unresolved_exact']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    notes,tempo,ppq=keyaudit.decode(played)
    assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    assert p['key']==cfg['key'] and p['registration']==registration and p['bass']==bass
    assert p['counterpoint']['required_motion']==motion and p['structure'][:-1]==voicings
    row=event(p)
    record['faults']=None if row is None else row['faults']
    if row and not row['faults']:
        assert row['degree']==degree and row['primary']==cfg['key']
        assert ledger['events'][-1]['destination']['degree']==degree
        first,last=ledger['slots'][-2:]
        root=last['bass']
        assert first['bass']==root+1
        assert sorted(((x-root)%12,y-x) for x,y in zip(first['voicing'],last['voicing']))==[
            (0,0),(5,-1 if degree=='V' else -2),(10,-3)]
        assert any(h==2 and m%12==root%12 and a<last['start']<u for a,u,m,h in notes)
    if not record['changed']:
        assert played==data and ledger24.fingerprint(p['fingering'])==fingerprint
        return record
    assert record['candidate'] and row and not row['faults'] and record['source_faults']
    assert p['round024']['omit']==sorted(omitted)
    assert played!=data
    before,clock,unit=keyaudit.decode(data)
    assert clock==tempo and unit==ppq
    locked=lambda raw:[n for n in raw if n[3]!=2 or n[0]<cut]
    assert locked(before)==locked(notes) and prior==assignments(p,cut)
    decision=p['round024']['anticipate25']
    assert decision['cut']==cut and decision['pinned']==len(prior)
    time=keyaudit.clock(tempo)
    record.update(pinned=len(prior),transfers=sum('transfer' in r for r in prior),cut=cut,
        join_s=round(time(row['join'])/(1.e6*ppq),6),
        new_support=sum(a>=cut for m,a,b,u in decision['orders']),
        restored=sum(a<cut for m,a,b,u in decision['orders']),
        removed=len(set(before)-set(notes)),added=len(set(notes)-set(before)))
    for raw in (data,played):
        (OUT/(sha256(raw).hexdigest()+'.mid')).write_bytes(raw)
    return record


def summary(rows):
    played=[v for v in rows if 'result' in v]
    return dict(requests=len(rows),played=len(played),new_declines=sum(r.get('new_decline',False) for r in rows),
                repaired=sum(v['changed'] for v in played),eligible=sum(v['candidate'] for v in played),
                absent=sum(v['faults'] is None for v in played),
                native=sum(v['native']=='repair' for v in played),ordinary=sum(v['native']=='ordinary' for v in played),
                before=sum(bool(v['source_faults']) for v in played),remaining=sum(bool(v['faults']) for v in played),
                distinct_changed=len({v['name'] for v in played if v['changed']}))


def main():
    assert digest(HERE/'frozen.json')==FREEZE
    plan=json.loads((HERE/'frozen.json').read_bytes())
    assert plan==bindings()
    results=[]
    with (OUT/'runs.jsonl').open('w') as out:
        for j,item in enumerate(plan['requests']):
            try:
                record=performance(item)
            except (ValueError,AssertionError,KeyError) as ex:
                import traceback
                traceback.print_exc()
                record=dict(name=item['name'],mode=item['mode'],group=item['group'],degree=item['degree'],
                    seed=item['cfg']['seed'],instrument=item['cfg']['instrument'],error=type(ex).__name__)
            results.append(record)
            print(json.dumps(record,sort_keys=True),file=out,flush=True)
            if (j+1)%32==0:
                print(j+1,summary(results),flush=True)
    assert plan==bindings()
    analyses={field:{v:summary([r for r in results if r[field]==v]) for v in sorted({r[field] for r in results})}
              for field in ('mode','group')}
    save(HERE/'results.json',dict(lock=FREEZE,runner=digest(HERE/'evaluate.py'),overview=summary(results),
                                 by=analyses,results=results))


if __name__=='__main__':
    main()

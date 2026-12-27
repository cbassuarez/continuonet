"""No retries outside native R044. Check obligations in the emitted performance."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect45 as c
import pivot45 as pivot


def run(i,old):
    import reader,keyaudit
    from r029 import join29
    from r024.physical.physical24 import analyze
    from r044 import back44
    from r028 import ground28
    import voice15
    native=(ground28.reserve,ground28.schedule,voice15.Player.prepare)
    events,short=[],[]
    with pivot.earlier(events),pivot.short_arrival(short):
        p=reader.chains(**c.JOBS[i]['cfg'])
    assert native==(ground28.reserve,ground28.schedule,voice15.Player.prepare)
    assert back44._active.get() is None
    trace=p['round024']
    mode=trace['rehearsal43']['mode']
    rec=c.verified(p)
    notes=p['fingering']['assignments']
    req=join29.sevenths(p,None)
    assert len(req)==c.JOBS[i]['cfg']['passes']
    missing=[m for m in old['marks'] if tuple(m) not in rec['marks']]
    failed=[]
    for k,r in req.items():
        try:join29.complete(p,{k:r},notes)
        except ValueError as exc:failed.append([k,str(exc)])
    raw=keyaudit.decode(reader.verified44(p))
    bad=analyze(p,raw)['summary']['unresolved_exact']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    info=trace['rehearsal43']
    if mode!='unresolved':
        assert info['reference']==old['midi']
        assert not (failed or missing or bad)
    else:assert rec['midi']==old['midi']
    return dict(index=i,mode=mode,pinned=info.get('pinned'),proposals=events,short=short,
         result=rec,failed=failed,missing=missing,obligation_misses=bad,
         same_clock=old['clock']==rec['clock'],same_lower=old['bass']==rec['bass'],
         net=rec['count']-old['count'],refusals=[r['reason'] for r in info['refusals']])


def test():
    old=json.loads((c.D/'inspection.json').read_bytes())
    report=dict(seal=c.enter(),script=c.sha(Path(__file__).read_bytes()),pivot=c.sha(Path(pivot.__file__).read_bytes()),
                source=c.sha((c.D/'inspection.json').read_bytes()),rows=[])
    assert old['seal']==report['seal']
    for item in old['cases']:
        i=item['index']
        row=run(i,item['source'])
        print(i,row['mode'],row['same_clock'],row['same_lower'],row['proposals'][:1],row['short'][:3],flush=True)
        report['rows'].append(row)
        (c.D/'trial.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':test()

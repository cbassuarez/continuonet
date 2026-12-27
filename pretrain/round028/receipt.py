"""Check archive, statement and hand ledgers, ordinary worker and audible experiments."""
from hashlib import sha256
from pathlib import Path
import json,re,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest
from round028.continuity import evidence


def main(player):
    def read(name):
        return load(HERE/(name+'.json'))
    takes=read('takes')
    items=takes['cases']
    old=read('../round027/takes')['cases']
    assert len(old)==98 and {k:items[k] for k in old}==old
    new=set(items)-set(old)
    assert len(new)==15
    worker=read('worker')
    assert set(worker['cases'])==new|set(read('../round027/worker')['cases'])
    result=verify(player,HERE,worker_count=takes['workerCount'])
    result['continuity']=evidence(result['checkpoint'])
    identity=result['checkpoint']['checkpoint']
    assert identity==takes['checkpoint']
    f=read('frozen')
    assert f['module']==digest(HERE/'ground28.py') and f['plan']==digest(HERE/'PLAN.md')
    assert f['hand']==digest(HERE/'hand/hand28.py')
    summary=read('results')
    proof=read('overlap')
    assert proof['frozen']==summary['frozen']==digest(HERE/'frozen.json')
    assert proof['archives']['reserved']==digest(player.with_suffix('.zip'))
    assert proof['archives']['ordinary']==read('../round027/checks')['archive']
    for panel in ('test','pilot'):
        s=summary[panel]
        assert s['models']['reserved']==player.name
        d=s['groups']['all']
        for arm in ('ordinary','reserved'):
            actual=proof['summary'][panel]['all'][arm]
            assert actual['issue_free']==d[arm+'_arrivals']
            assert actual['complete']==d[arm+'_readings']
            assert actual['played']==d[arm+'_played']
        assert not d['complete_regressions']
    for k in ('harpsichord-V','harpsichord-v','organ-V','organ-v'):
        group=summary['test']['groups'][k]
        assert group['reserved_readings']>group['ordinary_readings']
    guards=read('guards')
    assert guards['player']==player.name and len(guards['concurrent'])==10
    hand=read('hand/integrated')
    assert hand['player']==identity and hand['totals']==dict(fingers=8,same_fingers=204,explicit_wait=5,original_midi=212)
    assert all(r['margin_ms'][1]-r['margin_ms'][0]>=10 for r in hand['fingers'])
    route=read('route')
    assert route['session']==worker['session']
    assert set(route['probes'])==set(read('../round027/route')['probes'])|{k for k,e in takes['follow']}
    for name,r in route['probes'].items():
        a=items[name]
        assert r['total']==a['contacts'] and r['scheduled']>=r['expectedThrough']
        assert r['drawn'] and r['organ']==[a.get('instrument')=='organ']
        if name.startswith('ground-'):
            j=dict(takes['follow'])[name]
            assert (r['round'],r['local'],r['body'],r['shownBass'])==(j//4+1,j%4,4,43)
            assert abs(r['bass']-a['joins'][j//4]['second'])<=.002501
    serial,parallel=read('sound'),read('parallel')
    assert serial.get('method')=='serial triplicates'
    assert parallel['checkpoint']==identity
    assert len(serial['gestures'])==52 and len(parallel['gestures'])==49
    assert all((r['a'],r['b'])==(s['a'],s['b'])
               for r,s in zip(parallel['gestures'],serial['gestures'][:49],strict=True))
    for bank in (serial,parallel):
        assert all(len(r['rawPre'])==3 and r['pre']<1.e-5 and r['peak']>.001
                   and r['peak']>100*r['nullPeak'] for r in bank['gestures'])
    quality={r['a']:r['naturalMinusFlatDb'] for r in serial['gestures'] if 'naturalMinusFlatDb' in r}
    assert len(quality)==3 and all(x>0 and y<0 for x,y in quality.values())
    urls=re.findall(r'127\.0\.0\.1:8777/listen/([\w-]+)',(HERE/'README.md').read_text())
    assert set(urls)<=items.keys() and len(urls)>=8
    signal={k:dict(gestures=len(r['gestures']),median_prefix_peak=max(x['pre'] for x in r['gestures']),
            raw_prefix_peak=max(max(x['rawPre']) for x in r['gestures']),
            repeat_peak=max(x['nullPeak'] for x in r['gestures']),
            min_ratio=min(x['peak']/max(x['nullPeak'],1e-12) for x in r['gestures']))
            for k,r in [('serial',serial),('parallel',parallel)]}
    result.update(listed=urls,played_links=list(route['probes']),signal=signal,third_db=quality,
        returns28=summary['test']['groups']['all'],overlap=proof['summary']['test']['all'],
        hand=hand['totals'],inputs={k:digest(HERE/(k+'.json')) for k in (
        'takes','worker','sound','parallel','parity','route','results','checks','guards','overlap','frozen','pilot',
        'hand/integrated','dance/audit','growth/inventory','growth/rolls','growth/signs','early/results')})
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(player.name,result['direct']['all_distinct_midi'],result['worker'],result['saved'],result['contrasts'])


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

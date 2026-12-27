"""Check the archive, embedded memory, calibrated comparisons and actual browser playback."""
from pathlib import Path
from hashlib import sha256
import json,sys,re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.receipt import load,verify
from round027.build import packed,SEQUENCE
from round027.auditions import select


def main(player):
    read=lambda k:load(HERE/(k+'.json'))
    takes=read('takes')
    items=takes['cases']
    original=read('../round026/takes')['cases']
    assert len(original)==82 and {k:items[k] for k in original}==original
    new=items.keys()-original.keys()
    worker=read('worker')['cases']
    assert new<=worker.keys() and all(k.startswith('history-') for k in new)
    assert {k for k in worker if k not in new}==set(read('../round026/worker')['cases'])
    bank=load(player.parent/('takes-'+player.name)/'links.json')
    printed={k for k in new if 'mode' not in items[k]}
    assert len(printed)==6 and set(bank['writtenOut'])==printed
    result=verify(player,HERE,worker_count=26+len(new),
                  extra_sources={'r027/track26.py':(SEQUENCE/'track26.py').read_bytes(),'r027/state.bin':packed()})
    assert result['arrivals']['stress']['fixed26']==8 and result['arrivals']['new']['fixed26']==9
    for k in ('guards','paths','standard','fresh','clockcheck','precision/readback','earlier/results','earlier/extend'):
        assert read(k)['player']==player.name,k
    assert max(r['max_logit_error'] for r in read('precision/readback')['rows'].values())<1.e-10
    assert read('precision/play')['totals']['post8']['guarded_disagrees']==0
    assert read('standard')['counts']['full']=={'same':2,'activity':3,'changed':6,'blocked':7}
    assert sum(v['scores']+v.get('refused',0) for v in read('fresh')['groups'].values())==96
    assert read('fresh')['eligible']==read('fresh')['checked']
    assert sum(v['verified'] for v in read('paths')['tests'].values())==76
    assert read('guards')['concurrency']==14
    assert read('clockcheck')['explained']==read('clockcheck')['attempts']==154
    assert len(read('clockcheck')['unchanged_neutral'])==13
    sound=read('sound')['gestures']
    assert len(sound)==42 and all(len(r['rawPre'])==3 and r['peak']>100*r['nullPeak'] for r in sound)
    result['signal']=dict(median_prefix_peak=max(r['pre'] for r in sound),
                          single_prefix_peak=max(max(r['rawPre']) for r in sound),
                          repeat_deviation=max(r['nullPeak'] for r in sound),
                          smallest_peak_ratio=min(r['peak']/max(1.e-12,r['nullPeak']) for r in sound))
    fresh=read('fresh')
    choice=select(fresh['comparisons'])
    if choice:
        assert any(v['sha256']==choice[0]['trials'][choice[1]]['midi'] and v.get('mode')==choice[1] for v in items.values())
    data=player.parent/('fresh-'+player.name+'.json')
    assert sha256(data.read_bytes()).hexdigest()==fresh['sha256']
    route=read('route')
    assert route['session']==result['checkpoint']['session']
    assert set(route['probes'])==set(read('../round026/route')['probes'])|{k for k,e in takes['follow']}
    for name,row in route['probes'].items():
        a=items[name]
        assert row['total']==a['contacts'] and row['scheduled']>=row['expectedThrough']
        assert row['drawn'] and row['organ']==[a.get('instrument')=='organ']
        if name.startswith('history-'):
            position=a['event']
            cycle=8 if 'mode' in a else a['events']
            assert row['body']==cycle
            if name.startswith('history-late-bass-'):
                assert row['shownBass']==50
            expected=position//cycle+1,position%cycle
            assert abs(row['bass']-a['start'])<=.002501
        else:
            expected=(2,3) if name.startswith('return-') else (1,7)
        assert (row['round'],row['local'])==expected
    urls=re.findall(r'127\.0\.0\.1:8776/listen/([\w-]+)',(HERE/'README.md').read_text())
    assert set(urls)<=items.keys() and len(urls)>=8
    result.update(played_links=list(route['probes']),listed=urls,return_positions=read('clockcheck')['unique'],
                  standard=read('standard')['counts'],travel=read('paths')['tests'])
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['figures'],result['worker'],result['saved'],result['contrasts'])


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

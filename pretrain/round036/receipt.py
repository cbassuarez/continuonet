"""Reconcile old and new decisions, native output, browser contacts, and served files."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest

def read(k):return load(HERE/(k+'.json'))
def main(player):
    output=verify(player,HERE,worker_count=67,accepted_seeds=True)
    info=output['checkpoint']
    assert info['model']==digest(player.with_suffix('.zip'))
    assert info['wholeScoreLimit']==32 and info['entry']=='reader.chains'
    assert read('routes')['info']==info and read('routes')['count']==output['saved']==151
    assert output['contacts']==10722
    old=read('../round034/receipt')['checkpoint']
    assert read('routes')['prior']==old['checkpoint']
    for k in ('ui','bridge','transportBridge','entry'):assert old[k]==info[k]
    # The historic retry discrepancy predates this change. Only the order of
    # the field names in the set-derived diagnostics is immaterial.
    for prefix in ('','../round034/'):
        prior=read(prefix+'parity')
        assert not prior.pop('passed')
        assert prior.pop('player')['archive']==(old if prefix else info)['model']
        changed,=prior['direct']['failures']
        assert changed['index']==129
        changed['issues'][-1]['changed_ledger_fields'].sort()
        exact=read(prefix+'accepted')
        assert exact['passed'] and exact.pop('player')['archive']==(old if prefix else info)['model']
        assert exact.pop('retry_results')==digest(HERE/(prefix+'parity.json'))
        if prefix:
            assert prior==retry and exact==compare
        else:retry,compare=prior,exact
    output['accepted_seeds']=dict(direct=output.pop('direct'),bridge=output.pop('ordinary'))
    output['retry']=dict(difference=changed['name'],identical_to_parent=True)
    panels=read('replay')
    assert panels['archive']==info['model'] and not panels['errors']
    assert len(panels['changed'])==45
    for k,total,complete,repaired in [('fresh',238,94,28),('exposed',219,82,17)]:
        row=panels['panels'][k]
        assert (row['correct'],row['complete'],row['new'],row['requests'],row['joins'])==(total,complete,repaired,96,240)
    output['panels']=panels['panels']
    order=read('boundaries')
    assert [a for a,b in order['autonomous']]==[2880]*3+[1440]
    assert len(order['forced_declines'])==6 and order['ordinary']
    study=read('../round035/takes')
    archive=read('../round034/takes')
    report=read('takes')
    for name,v in archive['cases'].items():
        assert report['cases'][name]==v
    for name,v in study['cases'].items():
        assert report['cases']['prepare-'+name]['sha256']==v['sha256']
    worker=read('worker')['cases']
    assert len(report['preparations'])==4
    for name,v in report['preparations'].items():
        assert v['earlier'] and v['approach']==2880 and v['start']==1440
        assert worker[name]['midi']==report['cases'][name]['sha256']
    tested=[r for r in read('sound')['gestures'] if r['a'].startswith('prepare-')]
    assert len(tested)==4 and all(r['peak']>100*r['nullPeak'] for r in tested)
    output['preparations']=[dict(example=r['b'],pre=r['pre'],peak=r['peak']) for r in tested]
    controls=read('controls/results')
    assert controls['seal']['archive']==info['model'] and controls['baseline']==old['checkpoint']
    s=output['controls288']=controls['summary']
    assert (s['accepted'],s['identical'],s['previous_holds'],s['holds'],s['ranked_complete'])==(288,284,86,94,94)
    stream=read('continuity/results')
    assert stream['pins']==[old['checkpoint'],info['checkpoint']] and stream['repetitions']==2
    accepted=[row for v in stream['cases'].values() for row in v['identical_stream'].values() if 'contacts' in row]
    assert all(not r['earlier'] for r in accepted)
    assert len(accepted)==8 and sum(r['contacts'] for r in accepted)==375
    assert stream['cases']['harpsichord-major']['identical_stream']['conflict']['declined']
    output['stream']=dict(accepted=len(accepted),contacts=375,declined=1)
    for name in ('ordinary','dance'):
        r=read('ordinary/'+name)
        assert r['pins']['archive']==info['model'] and not r['differences']
        output[name]=r['counts']
    assert output['ordinary']['pairs']==208 and output['dance']['fixed']==output['dance']['ordinary']==360
    activity=read('activity/results')
    assert activity['archives']==[old['model'],info['model']] and activity['cases']==45
    assert activity['measure']==digest(HERE/'activity/check.py')
    output['hashes']={k:digest(HERE/k) for k in ['PLAN.md','prepare36.py','build.py','replay.py','boundaries.py',
        'auditions.py','receipt.py','routes.mjs','controls/results.json','continuity/results.json',
        'ordinary/ordinary.json','ordinary/dance.json','activity/results.json','../round035/transfer/summary.json',
        'replay.json','boundaries.json','takes.json','sound.json','routes.json','worker.json','accepted.json']}
    (HERE/'receipt.json').write_text(json.dumps(output,indent=1)+'\n')
    print(output['panels'],output['worker'],output['saved'],output['contrasts'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

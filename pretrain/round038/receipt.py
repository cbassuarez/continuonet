"""Reconcile old and new decisions, native output, browser contacts, and served files."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest

def read(k):return load(HERE/(k+'.json'))
def main(player):
    output=verify(player,HERE,worker_count=75,accepted_seeds=True)
    info=output['checkpoint']
    assert info['model']==digest(player.with_suffix('.zip'))
    assert info['wholeScoreLimit']==32 and info['entry']=='reader.chains'
    assert read('routes')['info']==info and read('routes')['count']==output['saved']==170
    assert output['contacts']==12781
    old=read('../round036/receipt')['checkpoint']
    assert read('routes')['prior']==old['checkpoint']
    for k in ('ui','bridge','transportBridge','entry'):assert old[k]==info[k]
    # The historic retry discrepancy predates this change. Only the order of
    # the field names in the set-derived diagnostics is immaterial.
    for prefix in ('','../round036/'):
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

    guard=read('guard/results')
    assert guard['candidate']['zip']==info['model']
    assert guard['reference']['zip']==old['model']
    assert guard['tests']==95 and not guard['errors']
    assert guard['summary']['panel']['status']=={'played':42,'declined':34}
    assert guard['summary']['protected']['status']=={'declined':6}
    test=read('transfer/'+player.name)
    rank=read('transfer/ranking')
    assert test['archive']==info['model'] and not test['failures']
    assert test['results']==digest(player.parent/'transfer'/(player.name+'.json'))
    assert test['ranking']==digest(HERE/'transfer/ranking.json')
    for name,want in rank['pins'].items():
        if name.startswith('rank38.'):assert digest(player/'r038/learning'/name)==want
    s=test['summary']
    assert (s['ordinary'],s['verified'],s['played'],s['declined'],s['calls'])==(96,240,87,153,110)
    assert s['tuning_checks']==336 and s['by_source']=={'reserved':69,'unreserved':18}
    assert s['by_clause']=={'return':65,'pre-ending':22}
    negative=read('guard/negative')
    assert negative['strict_witnesses']==72 and sum(negative['rejected'].values())==1368
    restore=read('restore/'+player.name)
    assert restore['pins']['archive']==info['model']
    assert restore['summary']['all']['requests']==96 and restore['summary']['played']['requests']==38
    output['replacement']=restore['summary']['played']
    tuning=read('transfer/alternate')
    assert tuning['archive']==info['model'] and tuning['added']==60
    assert abs(tuning['expected_hz']-tuning['actual_hz'])<1e-8
    stream=read('transport')
    assert stream['player']==player.name and len(stream['cases'])==4
    book=read('takes')
    worker=read('worker')['cases']
    levels=read('sound')
    assert levels['method']=='serial triplicates'
    loud={}
    assert len(book['answers'])==4
    for tag,v in book['answers'].items():
        pair=rank['first_pair'][book['cases'][tag]['instrument']]
        expected=pair['V' if tag.endswith('-major') else 'v']
        assert pair['same'] and v['slot']==pair['slot']==15
        assert expected['index']==v['index'] and expected['chosen']==[5,1]
        assert worker[tag]['midi']==expected['midi']==stream['cases'][str(v['index'])]['standalone']
        assert worker[tag]['notes']==worker[tag+'-plain']['notes']+2
        r,=[x for x in levels['gestures'] if x['a']==tag+'-plain' and x['b']==tag]
        assert r['peak']>100*r['nullPeak'] and abs(r['start']-v['start'])<.002501
        assert r['start']<v['aux']<r['start']+r['span']
        loud[tag]=dict(entrance=round(v['aux'],4),peak=r['peak'],earlier=r['pre'],relative_db=r['relative'])
    output.update(answers=s,levels=loud)
    output['hashes']={k:digest(HERE/k) for k in ['PLAN.md','answer38.py','build.py','auditions.py',
        'receipt.py','routes.mjs','transport.py','transport.json','learning/audit.json','learning/results.json',
        'guard/results.json','guard/negative.json','restore/'+player.name+'.json','transfer/'+player.name+'.json','transfer/panel.json','transfer/ranking.json',
        'transfer/choices.json','transfer/alternate.json','takes.json','sound.json','routes.json','worker.json','accepted.json','parity.json']}
    (HERE/'receipt.json').write_text(json.dumps(output,indent=1)+'\n')
    print(output['answers'],output['worker'],output['saved'],output['contrasts'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

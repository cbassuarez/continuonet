"""Bind R034's first-attempt recovery to both workers and prior deterministic deliveries."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round033.receipt import check,load,digest

def main(player):
    read=lambda name:load(HERE/(name+'.json'))
    accepted=read('accepted')
    raw=read('parity')
    assert accepted['passed'] and not raw['passed']
    assert accepted['direct']['ordered_digest']==read('../round033/parity')['direct']['ordered_digest']
    assert accepted['bridge']['ordered_digest']==raw['reference_schedule_digest']
    assert [v['index'] for v in raw['direct']['failures']]==[129]
    assert [v.get('index') for v in raw['bridge']['failures']]==[129,None]
    result=check(player,HERE,accepted_seeds=True)
    uid=result['checkpoint']['checkpoint']
    assert result['saved']==143 and result['worker']==63
    retry=read('retry')
    assert retry['current']['session']==result['checkpoint']['session']
    assert retry['prior']['session']==read('../round033/receipt')['checkpoint']['session']
    rescue=accepted['rescue']
    assert retry['query']==rescue['request']
    assert retry['current']['sha256']==rescue['sha256']
    assert retry['prior']['sha256']==rescue['prior_sha256']==retry['current']['exact']
    assert retry['prior']['seed']==71303 and retry['current']['seed']==71302
    old=read('../round033/takes')
    book=read('takes')
    for name,v in old['cases'].items():
        assert book['cases'][name]['sha256']==v['sha256']
        assert book['cases'][name].get('schedule')==v.get('schedule')
    assert len(book['recovered'])==2
    for name,r in book['recovered'].items():
        assert len(r['join'])==10
        assert read('worker')['cases'][name]['midi']==book['cases'][name]['sha256']
        view=read('browser')['examples'][name]
        assert view['slot']==r['slot'] and len(view['actual'])==book['cases'][name]['contacts']
        assert view['error']<=.002501
    ordinary=read('ordinary')
    assert ordinary['archive']==digest(player.with_suffix('.zip'))
    assert ordinary['counts']=={'same':196,'recovered':12}
    contacts=read('contacts/results')['cases']
    assert len(contacts)==12 and all(r['same_left_ticks'] and r['same_voicings'] and
        r['extension_notes']==7 and r['cadence_attacks']==9 for r in contacts)
    assert sorted(r['accepted_digest'] for r in contacts)==sorted(r['midi'] for r in ordinary['cases'])
    dance=read('dance')
    assert dance['current']['checkpoint']==uid and dance['attempted']==720 and not dance['changed']
    stress=read('stress/'+uid[:12])
    assert stress['pins']['checkpoint']==uid
    assert not stress['problems'] and stress['total']['requests']==288
    result['accepted_seeds']=dict(direct=result.pop('direct'),bridge=result.pop('ordinary'))
    result.update(retry=dict(identical=raw['passed'],requested=rescue['delivered'],prior=rescue['prior'],
            changed=raw['direct']['failures'][0]['name'],preserved=retry['current']['exact']),
        original=ordinary['counts'],dance_replays=dance['attempted'],stress=stress['total'])
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['worker'],result['saved'],result['original'],result['retry'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

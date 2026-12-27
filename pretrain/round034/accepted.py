"""Compare the performances at the exact seeds previously delivered. Keep original retry parity."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.parity import check as audit

def main(player,folder=HERE):
    version=int(folder.name[-3:])
    read=lambda path:json.loads((folder/path).read_bytes())
    prior=read('../round033/parity.json')
    original=read('parity.json')
    cases,palette=audit.requests()
    current=audit.player(player,version)
    assert original['player']==current and prior['passed'] and not original['passed']
    assert prior['pins']==original['pins']
    discrepancy,=original['direct']['failures']
    changed,refusals=original['bridge']['failures']
    i=changed['index']
    assert i==discrepancy['index']==129 and refusals['name']=='rejections'
    case,row=cases[i]
    assert case['config']['seed']==71302 and row['seed']==71303
    assert row['declined']==[['MR09 committed motions']]
    assert original['direct']['declines']==[v for v in prior['direct']['declines'] if v['index']!=i]
    assert original['bridge']['invalid']==prior['bridge']['invalid']
    def prior_failures(book):return [v for v in book['bridge']['first_failures'] if v[0]!=i]
    assert prior_failures(original)==prior_failures(prior)
    p=audit.reader.chains(**case['config'])
    data=audit.reader.verified34(p)
    assert audit.keyaudit.scan(*audit.keyaudit.decode(data))['passed']
    sha=audit.hash_bytes(data)
    assert changed['issues'][1]==dict(seed=71302,midi=sha)
    assert dict(field='sha256',actual=sha,expected=row['sha256']) in discrepancy['issues']
    adapter={}
    exec(compile(audit.source('bridge'),'bridge.py','exec'),adapter)
    q=list(audit.bridge_cases(cases,palette))[i][2]
    emit=lambda opts:json.loads(adapter['realize'](json.dumps(opts)))
    answer=emit(q)
    assert answer==emit(dict(q,tries=1)) and answer['sha256']==sha
    rerun=emit(dict(q,tries=1,seed=row['seed']))
    assert rerun['sha256']==row['sha256']
    rescue=dict(index=i,label=case['label'],request=q,delivered=answer['seed'],prior=row['seed'],
        sha256=sha,prior_sha256=rerun['sha256'],notes=len(answer['notes']),seconds=answer['length'],
        signs=p['mr09']['signs'],joined=p['mr09']['joined'])
    # No retry in either reader at the exact historical winning seeds.
    fixed=[(dict(c,config=dict(c['config'],seed=r['seed']),tries=1),dict(r,declined=[])) for c,r in cases]
    report=audit.direct(fixed,version)
    bridge=audit.adapter(fixed,palette)
    del bridge['responses']
    passed=(not report['failures'] and not report['declines'] and not bridge['failures']
         and not bridge['first_failures'] and report['ordered_digest']==prior['direct']['ordered_digest']
         and bridge['ordered_digest']==prior['bridge']['ordered_digest']==prior['reference_schedule_digest']
         and report['totals']==prior['direct']['totals'] and bridge['counts']==prior['bridge']['counts'])
    result=dict(player=current,pins=original['pins'],direct=report,bridge=bridge,
        comparison='replay at each prior delivered seed',rescue=rescue,passed=passed,
        retry_results=audit.hash_bytes((folder/'parity.json').read_bytes()))
    (folder/'accepted.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(passed,rescue)
    assert passed
if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE)

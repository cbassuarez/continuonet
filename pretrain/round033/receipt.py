"""Verify the sealed archive, device-independent replay, key display and sampler evidence."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest

def check(player,folder=HERE,*,accepted_seeds=False):
    read=lambda name:load(folder/(name+'.json'))
    book=read('takes')
    result=verify(player,folder,worker_count=book['workerCount'],accepted_seeds=accepted_seeds)
    info=result['checkpoint']
    old=read('../round031/takes')
    additional=book.get('recovered',{})
    assert len(old['cases'])==133 and len(book['cases'])==141+len(additional)
    for name,v in old['cases'].items():
        assert book['cases'][name]['sha256']==v['sha256']
        assert book['cases'][name].get('schedule')==v.get('schedule')
    assert len(book['pulsePairs'])==2
    worker=read('worker')['cases']
    for name,v in read('../round031/worker')['cases'].items():
        assert worker[name]==v
    browser=read('browser')
    assert browser['session']==info['session'] and browser['checkpoint']==info['checkpoint']
    assert not browser['errors'] and len(browser['examples'])==8+len(additional)
    pairs={}
    for row in book['pulsePairs']:
        a,b,c,d=row['ids']
        assert c in worker and d in worker
        assert book['cases'][a]['clock']==book['cases'][b]['clock']=='fixed'
        assert len({book['cases'][k]['seed'] for k in row['ids']})==1
        assert all(browser['examples'][k]['error']<.002501 for k in row['ids'])
        assert all(n[3]==2 for n in row['delta'])
        assert row['proposals'][0]['before']==row['proposals'][1]['before']
        assert row['proposals'][0]['draw']==row['proposals'][1]['draw']
        for u,v in [(a,b),(c,d)]:
            assert browser['examples'][u]['actual']!=browser['examples'][v]['actual']
        r,=[v for v in read('sound')['gestures'] if (v['a'],v['b'])==(a,b)]
        assert r['peak']>100*r['nullPeak'] and r['peak']>.001 and r['pre']<1e-5
        pairs[a]=dict(partner=b,slot=row['slot'],seed=row['seed'],moved=len(row['delta'])//2,
            unchanged=row['unchanged'],left=row['left'],peak=r['peak'],before=r['pre'],dbfs=r['dbfs'])
    result['dance']=pairs
    return result

def main(player):
    result=check(player)
    read=lambda name:load(HERE/(name+'.json'))
    info=result['checkpoint']
    uid=info['checkpoint'][:12]
    fit=read('results')
    assert fit['weights']==digest(HERE/'pulse33.json') and fit['runtime']==digest(HERE/'pulse33.py')
    assert fit['inventory']==digest(HERE/'inventory.json') and fit['code']==digest(HERE/'learn.py')
    assert not fit['CP']['passes'] and fit['SG']['passes']
    repair=read('recognize/repair')
    assert not repair['changed_deliveries'] and len(repair['restored'])==4
    d=read('recognize/'+uid+'-dance')
    assert not d['failures'] and d['pins']['archive']==info['model']
    assert not read('recognize/'+uid+'-dance-change')['fallback_differences']
    b=read('behavior/sealed')
    assert b['requests']['unconfirmed']==0 and b['requests']['verified']==159
    assert b['quantization']['midi']==0 and not b['repair']['changed_logs']
    assert all('accepted' in r for r in read('releases-'+uid)['fixture'])
    assert all('failures' in r for r in read('releases-bfdbf60bbf7b')['fixture'])
    result.update(held={k:dict(accuracy=v['accuracy'],p=v['exact']['p'],changed=v['changes']['right'])
           for k,v in d['comparisons'].items() if len(v['labels'])==2},delivery=b['requests'])
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['saved'],result['worker'],result['contrasts'],result['held'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

"""First changed in each six-digit test block. Two controls use the first playable seed."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'hand'))
from batch71 import read,hits,pan
from transfer71 import GROUPS,cases
from takes71 import reader,check,reading,L,seal,save,sha256
folder=L/'ordinary'/('takes-'+seal['source'])
folder.mkdir(parents=True,exist_ok=True)
out=dict(checkpoint=seal['checkpoint'],takes={})
report=dict(checkpoint=seal['checkpoint'],cases={})
for group in GROUPS:
    jobs=list(cases(group))
    rows=read('071',group,cases)
    index=next((j for j,r in enumerate(rows)if (r.get('response')or{}).get('status')=='played'),
               next(j for j,r in enumerate(rows)if 'error'not in r))
    tag,cfg=jobs[index]
    assert 1<=int(tag)<=999999 and cfg['passes']==1
    r=rows[index]
    p=reader.chains(**cfg)
    midi=check(p)
    assert sha256(midi).hexdigest()==r['raw'] and p['round024'].get('response71')==r.get('response')
    take=reading(p);take['rounds']=1
    name='source-r071-'+group
    (folder/(name+'.mid')).write_bytes(midi)
    out['takes'][name]=dict(config=cfg,take=take)
    response=r.get('response')
    if group in ('near','compound'):assert not hits(r)
    if group=='lower':assert r['slots'][-2]['pcs']==[7,2,10]
    report['cases'][name]=dict(group=group,seed=cfg['seed'],sha256=r['raw'],events=len(take['bass']),
          contacts=len(take['notes']),seconds=take['length'],instrument=cfg['instrument'],response=response,
          event=response['event'] if response else 10)
    print(name,tag,r['raw'][:10],flush=True)
save(folder/'source.json',out)
save(ROOT/'ordinary.json',report)

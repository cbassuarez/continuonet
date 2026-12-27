"""Out-of-exercise check of both fixed proposals."""
from pathlib import Path
from hashlib import sha256
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from offer import experiment,g,patch,reader,Counter,meta

def run():
    frozen=json.loads((HERE/'frozen.json').read_bytes())
    assert all(sha256((HERE/k).read_bytes()).hexdigest()==v for k,v in frozen['files'].items())
    rows=[]
    for idx,item in enumerate(frozen['cases']):
        cfg=item['cfg']
        row=dict(index=idx,seed=cfg['seed'],instrument=cfg['instrument'],degree=item['degree'],design=item['design'])
        rows.append(row)
        with patch.object(g,'plan',lambda *args:experiment(*args,row)):
            try:
                p=reader.chains(**cfg)
            except reader.NoReading as err:
                assert 'slot' not in row
                row['declined']=[e['stage'] for e in err.args[1]]
                continue
        row['midi']=sha256(reader.verified28(p)).hexdigest()
        row['approaches']=[a['faults'] for a in p['round024']['details']['approaches']]
        assert len(row['approaches'])==cfg['passes']
        if 'slot' in row or idx%12==0:print(idx,row.get('space',{}).get('refused',row.get('slot')),flush=True)
    report=dict(checkpoint=meta['sha256'],frozen=sha256((HERE/'frozen.json').read_bytes()).hexdigest(),
                rows=rows,declined=sum('declined' in r for r in rows),withdrawals=sum('slot' in r for r in rows))
    for name in ('space','unrestricted'):
        accepted=[r for r in rows if r.get(name,{}).get('accepted')]
        report[name]=dict(arms=Counter(r['instrument'] for r in accepted),
            designs=Counter(r['design'] for r in accepted),accepted=[r['index'] for r in accepted],
            outcomes=Counter(r[name].get('refused','yes') for r in rows if 'slot' in r))
        print(name,report[name])
    (HERE/'confirmation.json').write_text(json.dumps(report,indent=1,default=lambda a:a.item())+'\n')
if __name__=='__main__':
    run()

"""Secondary attribution on paired changes only, never a selection or acceptance test."""
from collections import Counter
from pathlib import Path
import gzip,sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]))
from pretrain.round056.trials.capture import info,run54,OUT,sha
PINS={'bare':('initial/grid.json','539318f8dd78dac0a9c4b73c878537cb358c3be10001be6d47300086cb547b3c'),
      'grid':('grid.json','d2dbc9ba5f6e5ff7262190c0b9b00cd5392a8c5fed2e675ff5ca765b0e93965f'),
      'early':('initial/candidate.json','792ff5735e6d5df36886e6db18532195acb74e39c2da520bf5715708bd3f2949')}
def load():
    old,player,meta=info()
    data=json.loads((D/'results.json').read_bytes())
    raw=gzip.decompress((OUT/(player.name+'.json.gz')).read_bytes())
    assert sha(raw)==data['capture']
    new=json.loads(raw)
    jobs={tuple(r['job']) for r in data['changed']}
    jobs.update((i,'lead','plain') for i,route,arm in list(jobs) if route=='return_')
    return old,new,jobs
def replay(key):
    old,new,jobs=load()
    panel=run54.locked()
    name,pin=PINS[key]
    meta=json.loads(run54.check(D.parent/name,pin))
    player=OUT.parent/meta['source']
    run54.check(player.with_suffix('.zip'),meta['after_sha256'])
    run54.init(player)
    rows=[]
    for i,j in enumerate(panel):
        past=None
        for route,cfg in j['jobs'].items():
            for arm,opts in run54.variants(route,j['width']):
                if (i,route,arm) not in jobs:continue
                row,h=run54.trial(cfg,j['width'],route,arm,opts,past if route=='return_' else None)
                if route=='lead' and arm=='plain':past=h
                assert 'midi' in row
                rows.append(dict(row,index=i,arm=arm,route=route))
    assert len(rows)==len(jobs)
    (OUT/(key+'.json.gz')).write_bytes(gzip.compress(run54.encode(rows),mtime=0))
    print(key,len(rows),flush=True)
def report():
    old,new,jobs=load()
    def index(rows):return {(r['index'],r['route'],r['arm']):r for r in rows}
    current,prior=index(new['rows']),index(old['rows'])
    sample={key:index(json.loads(gzip.decompress((OUT/(key+'.json.gz')).read_bytes()))) for key in PINS}
    def metrics(r):return r['midi'],r['fingers'],r['status']
    result=[]
    for key in sorted(jobs):
        a,b=prior[key],current[key]
        g,e=sample['grid'][key],sample['early'][key]
        base=sample['bare'][key]
        if key[1]=='lead':
            assert all(a['info']['digest']==r['info']['digest'] for r in (b,e,g,base))
            continue
        assert all(a['info'].get('before')==r['info'].get('before') for r in (b,e,g,base))
        idx=(metrics(b)!=metrics(g),metrics(b)!=metrics(e))
        cause=('both' if all(idx) else 'pulse' if idx[0] else 'resolution' if idx[1]
               else 'either' if metrics(a)!=metrics(b) else 'same')
        result.append(dict(job=key,difference=cause,changed=metrics(a)!=metrics(b),
            bare_same_as_old=metrics(base)==metrics(a),bare_same_as_new=metrics(base)==metrics(b),
            early_same_as_old=metrics(e)==metrics(a),grid_same_as_old=metrics(g)==metrics(a),
            midi=a['midi']!=b['midi'],states=[r['status'] for r in (a,e,g,b)],
            old_marks=a['literal'],early_marks=e['literal'],grid_marks=g['literal'],new_marks=b['literal']))
    out=dict(pins=PINS,results=result,midi=Counter(r['difference'] for r in result if r['midi']),
             groups={i:Counter(r['difference'] for r in result if r['job'][0]==i)
                     for i in sorted({r['job'][0] for r in result})})
    print(out['midi'],out['groups'])
    (D/'attribution.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:replay(sys.argv[1])

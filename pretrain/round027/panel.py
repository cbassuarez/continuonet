"""Fresh triple and compound controls on one archive. One independent call per condition."""
from pathlib import Path
import sys,os,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare
from compare import panel
OUT=HERE.parents[1]/'local/round027'


def setup(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert reader.round027 is reader.chains


def one(case,inst,seed):
    import reader
    meter,text=compare.SCORES[case]
    cfg=dict(panel.config('steps',seed),text=text,meter=meter,finish='C3*3',instrument=inst)
    count=Counter()
    rows=[]
    try:
        p=reader.chains(**cfg,repeat=dict(trace=True))
    except reader.NoReading:
        count['refused']+=1
        return count,None,rows
    count['scores']+=1
    x=compare.history(p)
    for v in p['voicelines']:
        if v.get('echo25'):
            count['positions']+=1
        for echo in v.get('echo25',[]):
            count['distances']+=1
            rows.append(compare.compare(cfg,case,p,x,v,echo['lag']))
            count['checked']+=1
    return count,p['round024']['sha256'],rows


def main(player,jobs):
    records=OUT/('panel-'+player.name)
    records.mkdir(parents=True,exist_ok=True)
    lock=sha256((HERE/'compare.py').read_bytes()+Path(__file__).read_bytes()+
                player.with_suffix('.zip').read_bytes()).hexdigest()
    cases=[(case,inst,seed) for seed in range(27001,27017) for case in compare.SCORES for inst in ('harpsichord','organ')]
    path=lambda k:records/('-'.join(map(str,k))+'.json')
    with ProcessPoolExecutor(max_workers=jobs,initializer=setup,initargs=(player,)) as pool:
        pending={pool.submit(one,*k):k for k in cases if not path(k).exists() or
                 json.loads(path(k).read_bytes())['lock']!=lock}
        for i,f in enumerate(as_completed(pending)):
            count,midi,rows=f.result()
            k=pending[f]
            tmp=path(k).with_suffix('.new')
            tmp.write_text(json.dumps(dict(lock=lock,count=count,midi=midi,rows=rows)))
            tmp.replace(path(k))
            if i%8==0:
                print(i+1,'of',len(pending),flush=True)
    setup(player)
    rows=[]
    totals={}
    for k in sorted(cases):
        entry=json.loads(path(k).read_bytes())
        assert lock==entry['lock']
        totals.setdefault('-'.join(k[:2]),Counter()).update(entry['count'])
        rows.extend(entry['rows'])
    compare.save('fresh',rows,player,totals)
    brief=json.loads((HERE/'fresh.json').read_bytes())
    brief['lock']=lock
    compact=[]
    for r in rows:
        tr=r['trials']
        if any(t['status'] in ('activity','changed') for t in tr.values()):
            compact.append(r)
    brief['comparisons']=compact
    brief['blocked_outside_screen']=sum(len(r.get('unexpected',[])) for r in rows)
    brief['outside_outcomes']=Counter(r['trials'][k]['status'] for r in rows for k in r.get('unexpected',[]))
    brief['sha256']=sha256((OUT/('fresh-'+player.name+'.json')).read_bytes()).hexdigest()
    compare.prior.old.save(HERE/'fresh.json',brief)
    print(totals)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),int(sys.argv[2]) if len(sys.argv)>2 else 4)

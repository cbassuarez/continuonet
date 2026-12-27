"""Contrasts from the first repeated seventh. Both models used the same lower hand and pulse."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round043'
read=lambda f:json.loads(f.read_bytes())

def main(player):
    tag=read(player/'r043/manifest.json')['sha256']
    out=L/('takes-'+player.name)
    out.mkdir(exist_ok=True)
    src=dict(checkpoint=tag,takes={})
    report=dict(checkpoint=tag,workerCount=4,cases={},memoryPairs=[],changes={})
    rows=list(map(json.loads,(L/(player.name+'.jsonl')).read_text().splitlines()))
    for label,seed in [('g-organ',420233),('a-keys',420113),('g-keys',420216),('a-organ',420130)]:
        name='r043-'+label
        ids=['plain-'+name,'return-'+name]
        pair,=[r for r in rows if r['seed']==seed]
        assert pair['changed'] and not pair['faults'] and pair['log']['pinned']
        files=[]
        for key,version,f in zip(ids,('42','43'),('source','digest')):
            base=L/f'case-{seed}-R0{version}'
            data=read(base.with_suffix('.json'))
            raw=base.with_suffix('.mid').read_bytes()
            assert sha256(raw).hexdigest()==pair[f]
            files.append(data)
            (out/(key+'.mid')).write_bytes(raw)
            cfg=data['settings']
            take=data['take']
            src['takes'][key]=dict(config=cfg,take=take)
            report['cases'][key]=dict(instrument=pair['instrument'],events=len(take['bass']),
                seconds=take['length'],contacts=len(take['notes']),seed=seed,sha256=pair[f])
        a,b=files
        assert a['settings']==b['settings'] and a['tempo']==b['tempo'] and a['registration']==b['registration']
        assert a['take']['bass']==b['take']['bass']
        lower=lambda v:[n for n in v['fingers'] if n['track']!=2]
        assert lower(a)==lower(b)
        y=a['positions'][0]
        assert y['faults'] and y['slot']==6 and not b['positions'][0]['faults']
        join=y['join']
        def grip(q):return [s['voicing'] for s in q['structure'][6:8]]
        def crossing(q):return [r for r in q['fingers'] if r['tick']<join<r['end'] and r['track']==2]
        start,end=grip(b)
        hold,=[m for m,n in zip(start,end) if m==n]
        assert any(r['pitch']==hold for r in crossing(b))
        report['changes'][ids[1]]=dict(position=7,join=b['take']['bass'][7],qual=y['degree'],
              earlier=grip(a),now=grip(b),held=hold,oldFaults=y['faults'],crossings=[crossing(a),crossing(b)])
        report['memoryPairs'].append(dict(name=name,ids=ids,event=7,instrument=pair['instrument']))
    (out/'source.json').write_text(json.dumps(src)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

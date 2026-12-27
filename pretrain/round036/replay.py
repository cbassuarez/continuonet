"""Compare both R035 panels against native baseline and sealed candidate, without planner hooks."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import sys,json,os
HERE=Path(__file__).resolve().parent
PRE=HERE.parent/'round035'
sys.path.insert(0,str(PRE))
import panel
from horizon import replay,PLAYER
LOCAL=HERE.parents[1]/'local/round036'
read=lambda f:json.loads(f.read_bytes())

def init(player):
    replay.setup(player,list(replay.requests()))

def cases():
    for group,path,log in [('exposed',HERE.parent/'round028/frozen.json','panel.json'),
                           ('fresh',PRE/'transfer/panel.json','transfer/results.json')]:
        items=read(path)
        if isinstance(items,dict):items=items['test']
        rows=read(PRE/log)['results']
        for i,(item,r) in enumerate(zip(items,rows,strict=True)):
            assert r['index']==i and r['degree']==item['degree'] and r['design']==item['design']
            yield dict(group=group,index=i,item=item,expected=r)

def one(job):
    import reader,keyaudit,mr09
    from r025.anticipate.anticipate25 import commitments
    item=job['item']
    p=reader.chains(**item['cfg'])
    data=reader.verified34(p)
    raw=keyaudit.decode(data)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    ns,tempo,ppq=raw
    expected=job['expected']
    trial=expected.get('earlier',{})
    changed=bool(trial.get('selected'))
    cut=trial['attempts'][-1]['cut'] if changed else None
    meta=p['round024'].get('ground28',{})
    row=dict(group=job['group'],index=job['index'],reading=panel.inspect(p,item),full=replay.digest(p['fingering']['assignments']),
             clock=replay.digest(tempo),omitted=p['round024']['omit'],earlier=meta.get('earlier',False),
             score=replay.digest([p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')]))
    if changed:
        pins=commitments(p,cut)
        rank=[v for v in p['structure'] if round(960*v['t'])<cut]
        row.update(locked=replay.digest([rank,sorted(pins.items()),panel.h.contacts(ns,cut)]),
                   pinned=len(pins),approach=meta.get('approach'),start=meta.get('start'),announced=meta.get('pinned'))
    return row

def batch(target,tasks,workers):
    with ProcessPoolExecutor(max_workers=workers,initializer=init,initargs=(target,)) as pool:
        result=[]
        for r in pool.map(one,tasks):
            result.append(r)
            if len(result)%48==0:print(target.name,len(result),flush=True)
        return result

def main(target):
    tasks=list(cases())
    assert len(tasks)==192
    baseline=LOCAL/'baseline.json'
    assert replay.file(PLAYER.with_suffix('.zip'))==read(PRE/'panel.json')['pins'][PLAYER.name+'.zip']
    signature=replay.digest([replay.file(Path(__file__)),replay.file(PLAYER.with_suffix('.zip')),tasks])
    if not baseline.exists() or read(baseline)['signature']!=signature:
        base=batch(PLAYER,tasks,3)
        baseline.write_text(json.dumps(dict(signature=signature,results=base))+'\n')
    base=read(baseline)['results']
    trial=batch(target,tasks,3)
    out=dict(player=target.name,archive=replay.file(target.with_suffix('.zip')),signature=signature,panels={},changed=[],errors=[])
    for job,b,r in zip(tasks,base,trial,strict=True):
        i=job['index']
        group=job['group']
        exp=job['expected']
        v=exp.get('earlier',{})
        selected=bool(v.get('selected'))
        expected=v if selected else exp['base']
        stats=out['panels'].setdefault(group,Counter())
        stats['requests']+=1
        stats['joins']+=len(expected['joins'])
        stats['default']+=b['reading']['correct']
        stats['correct']+=r['reading']['correct']
        stats['complete']+=int(r['reading']['correct']==len(expected['joins']))
        failures=[]
        for k in ('group','index','clock','score'):
            if r[k]!=b[k]:failures.append(k)
        for label,actual,want in [('ordinary',b['reading'],exp['base']),('candidate',r['reading'],expected)]:
            if any(actual[k]!=want[k] for k in ('correct','midi','joins')):failures.append(label)
        if r['earlier']!=selected or b['earlier']:failures.append('selection')
        if selected:
            a=v['attempts'][-1]
            if (r['pinned']!=r['announced'] or r['locked']!=b['locked'] or
                r['start']!=a['cut'] or r['approach']!=a['start']):failures.append('prefix')
            if sorted(set(r['omitted'])-set(b['omitted']))!=v['omissions']:failures.append('omissions')
            stats['new']+=1
            out['changed'].append(r)
        else:
            if r!=b:failures.append('unplanned change')
            else:stats['unchanged']+=1
        if failures:out['errors'].append(dict(group=group,index=i,issues=failures,old=b,new=r))
    out.update(native=replay.digest(trial),ordinary=replay.digest(base))
    (HERE/'replay.json').write_text(json.dumps(out,indent=1)+'\n')
    print(out['panels'],len(out['errors']))
    assert not out['errors']
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

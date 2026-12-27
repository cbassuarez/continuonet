"""Cost of reserving an earlier grip, controlled R028 carriers under the sealed R034 reader."""
import sys,json
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from contextlib import nullcontext
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import horizon as h
import pin

def init():
    h.replay.setup(h.PLAYER,list(h.replay.requests()))

def inspect(p,item):
    import keyaudit,reader,substitution15
    q=item['cfg']
    raw=reader.verified34(p)
    ns,tempo,ppq=keyaudit.decode(raw)
    assert ppq==960 and keyaudit.scan(ns,tempo,ppq)['passed']
    assert substitution15.verify(ns,tempo,ppq,p['fingering']['assignments'])
    roots={'Am':4,'Bm':6,'Dm':9,'Fm':0}
    root=roots[q['key']]
    third=4 if item['degree']=='V' else 3
    step={0:0,5:third-5,10:-3}
    n=len(q['text'].replace('|',' ').split())
    checked=[]
    for k in range(q['passes']):
        i=n*(k+1)-2
        a,b=p['structure'][i:i+2]
        t,j,z=[round(v*ppq) for v in (a['t'],b['t'],b['t']+b['d'])]
        assert a['b']==b['b']+1 and b['b']%12==root
        assert any(x==j and m==b['b'] and hand==0 for x,u,m,hand in ns)
        assert b['degrees'][3]==(root+third)%12
        old,new=a['voicing'],b['voicing']
        desired=[m+step[(m-root)%12] for m in old]
        held,=[m for m in old if m%12==root]
        active={(m-root)%12 for x,u,m,hand in ns if hand==2 and x<=j+(z-j)//5<u}
        def cover(m,l,r):
            return sum(max(0,min(u,r)-max(x,l)) for x,u,k,hand in ns if m==k and hand==2)/(r-l)
        faults=[]
        if list(new)!=desired:faults.append('ranks')
        if not any(hand==2 and m==held and x<j<u for x,u,m,hand in ns):faults.append('tie')
        if third not in active or 7-third in active:faults.append('third')
        if any(cover(m,t,j)<.2 or cover(v,j,z)<.2 for m,v in zip(old,desired,strict=True) if m!=held):
            faults.append('coverage')
        checked.append(dict(slot=i,errors=faults))
    return dict(joins=checked,midi=h.replay.hash_bytes(raw),correct=sum(not v['errors'] for v in checked))

def compare(base,p,at,cut,trial):
    import keyaudit,reader
    from r024.physical.physical24 import analyze
    from r025.anticipate.anticipate25 import commitments
    def contacts(v):return keyaudit.decode(reader.verified34(v))
    old,new=contacts(base),contacts(p)
    a,b=old[0],new[0]
    assert old[1:]==new[1:] and h.contacts(a,cut)==h.contacts(b,cut)
    assert commitments(base,cut)==commitments(p,cut)
    for k in ('bass','seed','key','registration','expanded','meter','instrument'):
        assert base[k]==p[k]
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert not analyze(p,new)['summary']['unresolved_exact']
    x,y=commitments(base,at),commitments(p,at)
    before=lambda v:[n for n in v['structure'] if round(n['t']*960)<cut]
    assert before(base)==before(p)
    trial.update(added=sorted(set(h.contacts(b,at))-set(h.contacts(a,at))),
        removed=sorted(set(h.contacts(a,at))-set(h.contacts(b,at))),
        same_earlier_fingers=x==y,omissions=sorted(set(p['round024']['omit'])-set(base['round024']['omit'])),
        earlier_changed=sorted([key for key in x.keys()&y.keys() if x[key]!=y[key]]),
        total_added=len(set(b)-set(a)),total_removed=len(set(a)-set(b)))

def run(req):
    from r028 import ground28
    import reader
    i,item=req
    q=item['cfg']
    row=dict(index=i,design=item['design'],degree=item['degree'],instrument=q['instrument'])
    try:base=reader.chains(**q)
    except reader.NoReading:
        return dict(row,declined=True)
    row['base']=inspect(base,item)
    if row['base']['correct']==q['passes']:return row
    guard=base['round024'].get('ground28')
    if not guard or guard['selected'] or not guard['faults']:
        return dict(row,skipped='no unselected plan')
    native=ground28.prove
    profile=ground28.schedule
    for kind in ('release','earlier'):
        attempts=[]
        offered=set()
        def prove(b,t,start,omit):
            cut,distance,whole=h.bound(b,start,int(kind=='earlier'))
            record=dict(cut=cut,distance=distance,whole=whole,start=start)
            attempts.append(record)
            native(b,t,cut,omit)
            record['accepted']=True
        def previous(b,r):return pin.prior(b,r,profile,offered)
        with patch.object(ground28,'prove',prove),patch.object(ground28,'schedule',previous) if kind=='release' else nullcontext():
            try:p=reader.chains(**q)
            except reader.NoReading:
                row[kind]=dict(declined=True)
                continue
        result=inspect(p,item)
        g=p['round024']['ground28']
        trial=row[kind]=dict(**result,attempts=attempts,proposals=sorted(offered),selected=g['selected'],refusals=g['refusals'])
        if not g['selected']:
            assert result==row['base']
            continue
        r=attempts[-1]
        assert r['accepted'] and result['correct']==q['passes']
        compare(base,p,r['start'],r['cut'],trial)
    return row

def main():
    carrier=HERE.parent/'round028/frozen.json'
    assert h.replay.file(carrier)=='30d2116f8686127803b78bfc7177e98c546b568567d79b1a411830e3af516d8a'
    items=json.loads(carrier.read_bytes())['test']
    assert len(items)==96
    results=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init) as pool:
        for r in pool.map(run,enumerate(items)):
            results.append(r)
            if len(results)%12==0:print(len(results),flush=True)
    def summarize(kind):
        totals=Counter()
        for r in results:
            base=r.get('base')
            if not base:
                totals['baseline_declined']+=1
                continue
            trial=r.get(kind,base)
            if trial.get('declined'):
                totals['trial_declined']+=1
                continue
            totals['all']+=int(trial['correct']==len(trial['joins']))
            totals['joins']+=trial['correct']
            if trial.get('selected'):
                totals['changed']+=1
                totals['changed_prefix']+=int(bool(trial['added'] or trial['removed']))
                totals['new_omissions']+=len(trial['omissions'])
                totals['changed_fingers']+=int(not trial['same_earlier_fingers'])
        return totals
    summary={k:summarize(k) for k in ('base','release','earlier')}
    print(summary)
    reports=dict(summary=summary,results=results,pins={p.name:h.replay.file(p) for p in [
       carrier,h.PLAYER.with_suffix('.zip'),HERE/'RELEASE.md',HERE/'panel.py',HERE/'pin.py',HERE/'horizon.py']})
    (HERE/'panel.json').write_text(json.dumps(reports,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()

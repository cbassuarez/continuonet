"""Reconcile installed-sample estimates against the actual schedules and their control."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'round139'))
from listen139 import samples,read,digest
from changed139 import compare
TAGS='reported explicit controls known other late meter long families transfer'.split()

def collect(v):
    byid={}
    counts={}
    traces=[]
    groups=defaultdict(list)
    inputs=['reported']if v=='139'else TAGS[:-1]if v=='140'else TAGS
    for tag in inputs:
        ref,now=read(138,tag),read(v,tag)
        total=Counter()
        assert set(ref)==set(now)=={k for k,c,w in samples(tag)}
        for name,c,w in samples(tag):
            x,y=ref[name],now[name]
            uid=digest(c)
            if uid in byid:
                assert byid[uid]==(x.get('midi'),y.get('midi'))
                total['duplicate']+=1
                continue
            byid[uid]=(x.get('midi'),y.get('midi'))
            if 'failed'in x or 'failed'in y:
                assert tag=='controls' and name.startswith('light-')
                assert x['failed']==y['failed']=='Unknown ornament position'
                total['invalid']+=1
                continue
            assert all(x[k]==y[k]for k in ('written','grips','clock','left'))
            assert x['keys']==y['cancel']
            assert (x['midi']!=y['midi'])==(x['keys']!=y['keys'])==bool(y['extra'])
            assert x['contacts']+y['extra']==y['contacts']
            total.update(valid=1,contacts=y['contacts'],changed=int(bool(y['extra'])),lifted=y['extra'])
            if tag=='reported'and (y['extra']or y['trial'].get('changedGrip')):
                traces.append(dict(name=name,lifts=y['extra'],reason=y['trial'],offMs=[x['uncovered'],y['uncovered']]))
            if tag in ('explicit','controls'):assert not y['extra']
            if tag=='transfer'and y['extra']:
                for code in ('half','evaded','phrygian'):
                    if y['proof'].get(code):
                        assert y['proof'][code]==1
                        if code=='phrygian':assert name.startswith('sixth-')
        counts[tag]=total
    total=sum(counts.values(),Counter())
    if v!='139':
        for tag,k,x,y in compare(v):
            category='-'.join(k.split('-')[:2])if tag=='transfer'else tag
            assert y['off'][0]<=x['off'][0]+.01
            groups[category].append((x,y))
        assert sum(map(len,groups.values()))==total['changed']
    def credit(pairs):
        return dict(count=len(pairs),uncoveredSeconds=[round(sum(p[i]['off'][0]for p in pairs)/1000,3)for i in (0,1)],
                    longestMs=[max(p[i]['off'][1]for p in pairs)for i in (0,1)],
                    strictlyBetter=sum(y['off'][0]<x['off'][0]for x,y in pairs))
    return dict(source=json.loads((P/f'round{v}'/'candidate.json').read_bytes())['after_sha256'],
                requests=digest(sorted(byid.items())),counts=counts,total=total,reported=traces,
                changed={k:credit(g)for k,g in groups.items()})

def result():
    panels={v:collect(v)for v in ('139','140','141','142')}
    assert [p['total'].get('changed',0)for p in panels.values()]==[0,8,77,106]
    return panels

if __name__=='__main__':
    z=result();path=D/'study.json'
    if '--check'in sys.argv:assert z==json.loads(path.read_bytes())
    else:path.write_text(json.dumps(z,indent=1,sort_keys=True)+'\n')
    for k,p in z.items():print(k,p['total'])

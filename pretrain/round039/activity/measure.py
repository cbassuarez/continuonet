"""Paired activity and literal common-key observations. No generation or solver here."""
from collections import Counter
from pathlib import Path
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect import c,t,inputs,HERE,WORK,OUT

BASIC={'place','spread','resolution'}
ORDERS=('prior','first','later_failed','later_clean')


def load():
    rep,transfer=inputs()
    comparisons=t.pinned(WORK/'transfer/pairs.json',transfer['pins']['pairs'])['results']
    outputs=[]
    for version,player,which in [('38',t.PLAYER,'old'),('39',c.PLAYER,'new')]:
        saved=json.loads(gzip.decompress((OUT/f'{version}.json.gz').read_bytes()))
        index=t.pinned(WORK/f'replay-{player.name}.json',rep['pins'][player.name])['rows']
        for row,change in zip(saved,rep['changed'],strict=True):
            k,i=row['panel'],row['index']
            match,=[r for r in index if r['panel']==k and r['index']==i]
            assert (k,i)==(change['panel'],change['index'])
            assert row['midi']==match['midi'] and row['ground'].get('continued39')==match['hold']
            assert row['checks']=={str(r['slot']):r['issues'] for r in match['joins']}
        name=player.parent.name+'/'+player.name
        raw=t.pinned(WORK/f'transfer/{player.name}.json',transfer['pins'][name]['results'])['results']
        for change in transfer['changed']:
            i=change['index']
            row=raw[i]
            ref=comparisons[i][which]
            assert row['midi']==change[which]==ref['midi']
            assert row['index']==i and row['status']=='played'
            assert [sum(n['hand']=='R' and (not marked or n['kind'] not in BASIC)
                        for n in row['actions']) for marked in (False,True)]==[ref['right'],ref['active']]
            saved.append(dict(row,panel='round039',design=change['design'],degree=change['degree'],
                              instrument=change['instrument'],checks={str(r['slot']):r['issues'] for r in ref['joins']}))
        outputs.append(saved)
    assert len(outputs[0])==len(outputs[1])==17
    return zip(*outputs,strict=True)


def tick(q):
    return round(q*960)


def slot_stats(p):
    actual=[(t,u,m,h) for t,u,m,h in p['notes']]
    labels=sorted((tick(n['on']),tick(n['end']),n['m'],0 if n['bass'] else 2 if n['hand']=='R' else 1)
                  for n in p['actions'])
    fingers=sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in p['assignments'])
    assert actual==fingers==labels
    result=[]
    for j,s in enumerate(p['structure']):
        start,end=tick(s['t']),tick(s['t']+s['d'])
        right=[n for n in p['actions'] if n['hand']=='R' and n['i']==j]
        assert all(start<=tick(n['on'])<end for n in right)
        assert len(right)==sum(h==2 and start<=a<end for a,b,k,h in actual)
        types=Counter(n['kind'] for n in right)
        active=sum(n['kind'] not in BASIC for n in right)
        outside=sum(n['m']%12 not in s['pcs'] for n in right)
        result.append(dict(right=len(right),nonbasic=active,outside=outside,types=types))
    assert sum(x['right'] for x in result)==sum(h==2 for a,b,m,h in actual)
    return result


def join(p,i):
    a,b=p['structure'][i:i+2]
    t,j,z=map(tick,(a['t'],b['t'],b['t']+b['d']))
    probe=j+(z-j)//5
    root=b['b']%12
    third=(b['degrees']['3']-root)%12
    step={0:0,5:third-5,10:-3}
    src=a['voicing']
    want=[m+step[(m-root)%12] for m in src]
    pitch,=[m for m in src if m%12==root]
    keys=[n for n in p['assignments'] if n['track']==2]
    reach=[n for n in keys if n['pitch']==pitch]
    carry=[n for n in reach if n['tick']<j<n['end']]
    early={n['pitch'] for n in keys if n['tick']<=probe<n['end']}
    pcs={(m-root)%12 for m in early}
    def enough(pitch,start,end):
        return 5*sum(max(0,min(end,n['end'])-max(start,n['tick']))
                     for n in keys if n['pitch']==pitch)>=end-start
    faults=set()
    if want!=b['voicing']:faults.add('ranks')
    if not carry:faults.add('tie')
    if third not in pcs or 7-third in pcs:faults.add('third')
    if any(not enough(x,t,j) or not enough(y,j,z) for x,y in zip(src,want,strict=True) if x!=y):
        faults.add('coverage')
    assert faults==set(p['checks'][str(i+1)])
    previous=[n for n in reach if n['tick']<j]
    data=dict(pitch=pitch,join=j,probe=probe,stop=z,has_successor=i+2<len(p['structure']),issues=sorted(faults),complete_at_probe=set(want)<=early,
              pitch_at_probe=pitch in early,locked_at_probe=False)
    if carry:
        n,=carry
        data.update(tick=n['tick'],end=n['end'],finger=n['finger'],transfer=n.get('transfer'),
                    locked_at_probe=n['end']>probe,origin='before' if n['tick']<t else 'approach')
        mode=data['origin']+('_long' if data['locked_at_probe'] else '_short')
    elif any(n['pitch']%12==root and n['tick']<j<n['end'] for n in keys):
        mode='other_octave'
    elif any(j<=n['tick']<=probe for n in reach):
        mode='renewed'
    else:
        mode='released'
    data['during']=[n['tick'] for n in reach if t<=n['tick']<j]
    data['arrival']=[n['tick'] for n in reach if j<=n['tick']<z]
    data['open']=[[n['tick'],n['end'],n['finger']] for n in reach if n['tick']<t<n['end']]
    if previous:
        n=max(previous,key=lambda n:n['tick'])
        data['latest']=[n['tick'],n['end'],n['finger']]
    return dict(data,mode=mode)


def inspect(a,b):
    common=('panel','index','design','degree','instrument','clock')
    assert all(a[k]==b[k] for k in common)
    old,new=slot_stats(a),slot_stats(b)
    assert a['midi']!=b['midi'] and len(old)==len(new)
    x,y=a['ground'],b['ground']
    assert x['source']==a['midi']==y['source'] and not x['selected'] and y['selected']
    assert x['faults']==y['faults']
    assert set(a['omit'])|set(y['suppressed'])==set(b['omit'])
    before={r['slot']:r['issues'] for r in x['faults']}
    first=min(before)
    assert first==y['continued39']['approach']
    assert not any(r['faults'] for r in b['details'])
    assert [r['slot'] for r in a['details'] if r['slot']>=first]==y['held']
    assert sorted(before)==[r['slot'] for r in a['details'] if r['faults']]
    info={k:a[k] for k in common if k not in ('clock','omit')}
    info.update(midi=[a['midi'],b['midi']],omitted=a['omit'],extra=y['suppressed'])
    groups={}
    joins=[]
    following={}
    for row in a['details']:
        i=row['slot']
        assert row['family']=='retained-seventh' and row['faults']==before.get(i,[])
        v,w=join(a,i),join(b,i)
        assert bool(v['issues'])==bool(row['faults']) and not w['issues']
        phase=('prior' if i<first else 'first' if i==first else 'later_failed' if row['faults'] else 'later_clean')
        if phase!='prior':
            assert new[i+1]['right']==2 and new[i+1]['nonbasic']==0
        if i==first:
            hold=y['continued39']
            assert ([hold['tick'],hold['original'],hold['finger']] in v['open'] and
                    w['latest']==[hold['tick'],hold['end'],hold['finger']] and
                    v['pitch']==w['pitch']==hold['pitch'])
        linked=dict(phase=phase,role=row['clause'],arrival=i+1,policy=row['faults'],old=v,new=w)
        joins.append(linked)
        for n,which in ((i-1,'preceding'),(i,'approach'),(i+1,'arrival')):
            assert n not in groups
            groups[n]=phase+'_'+which
        if i+2<len(old):following[i+2]=phase
    slots=[]
    for n,(prev,now) in enumerate(zip(old,new,strict=True)):
        group=groups.get(n,'earlier_other' if n<first else 'finish' if n==len(old)-1 else 'later_other')
        if n<first:assert prev==now
        slots.append(dict(slot=n,group=group,following=following.get(n),old=prev,new=now))
    return dict(info,slots=slots,joins=joins)


def total(rows):
    def arm(k):
        return dict(right=sum(r[k]['right'] for r in rows),
                    nonbasic=sum(r[k]['nonbasic'] for r in rows),
                    active=sum(bool(r[k]['nonbasic']) for r in rows),
                    outside=sum(r[k]['outside'] for r in rows))
    def measure(k):
        delta=[r['new'][k]-r['old'][k] for r in rows]
        return dict(gain=sum(v for v in delta if v>0),loss=sum(-v for v in delta if v<0),
                    more=sum(v>0 for v in delta),less=sum(v<0 for v in delta),same=delta.count(0))
    return dict(slots=len(rows),old=arm('old'),new=arm('new'),right=measure('right'),nonbasic=measure('nonbasic'))


def roots(rows):
    def arm(k):
        return dict(modes=Counter(r[k]['mode'] for r in rows),
                    approach_attacks=sum(len(r[k]['during']) for r in rows),
                    arrival_attacks=sum(len(r[k]['arrival']) for r in rows),
                    tied_past_arrival=sum(r[k]['has_successor'] and r[k].get('end',0)>r[k]['stop'] for r in rows),
                    finger=Counter(r[k]['finger'] for r in rows if 'finger' in r[k]),
                    transfers=sum(bool(r[k].get('transfer')) for r in rows),
                    tied=sum('tie' not in r[k]['issues'] for r in rows),
                    locked_at_probe=sum(r[k]['locked_at_probe'] for r in rows),
                    complete_at_probe=sum(r[k]['complete_at_probe'] for r in rows))
    return dict(joins=len(rows),roles=Counter(r['role'] for r in rows),
                policy=Counter(why for r in rows for why in r['policy']),
                issues=Counter(why for r in rows for why in r['old']['issues']),
                old=arm('old'),new=arm('new'),
                same_pitch=sum(r['old']['pitch']==r['new']['pitch'] for r in rows),
                same_tied_key=sum('tick' in r['old'] and all(r['old'].get(k)==r['new'].get(k)
                  for k in ('tick','pitch','end','finger','transfer')) for r in rows))


def summary(pairs):
    slots=[s for r in pairs for s in r['slots']]
    links=[j for r in pairs for j in r['joins']]
    whole=[total(r['slots']) for r in pairs]
    groups={g:total([s for s in slots if s['group']==g]) for g in sorted({s['group'] for s in slots})}
    tied={g:roots([j for j in links if j['phase']==g]) for g in ORDERS}
    following={g:total([s for s in slots if s['following']==g]) for g in ORDERS}
    categories={}
    for r in pairs:
        for j in r['joins']:
            tag=j['phase']+'_'+j['role']
            categories.setdefault(tag,[]).append((j,r['slots'][j['arrival']]))
    split={tag:dict(arrival=total([s for j,s in vals]),holds=roots([j for j,s in vals]))
           for tag,vals in categories.items()}
    nonbasic=total(whole)
    nonbasic['readings']=nonbasic.pop('slots')
    for arm in ('old','new'):
        nonbasic[arm]['active_readings']=nonbasic[arm].pop('active')
    assert sum(r['old']['right'] for r in groups.values())==nonbasic['old']['right']
    assert sum(r['new']['nonbasic'] for r in groups.values())==nonbasic['new']['nonbasic']
    return dict(requests=len(pairs),joins=len(links),
                omitted=sum(len(r['omitted']) for r in pairs),extra=sum(len(r['extra']) for r in pairs),
                whole=dict(reading_changes=nonbasic,slot_changes=total(slots)),
                slots=groups,following=following,joins_by_type=tied,by_role=split)


def main():
    assert __debug__
    pairs=[inspect(a,b) for a,b in load()]
    details=t.encoded(pairs)
    (OUT/'observations.json').write_bytes(details)
    files=[Path(__file__),HERE/'collect.py',c.HERE/'capture.py',t.HERE/'trace39.py']
    result=dict(scripts={f.name:t.sha(f.read_bytes()) for f in files},
        trace=t.sha(details),overall=summary(pairs),panels={},cases=[])
    for panel in ('round028','round035','round038','round039'):
        part=[r for r in pairs if r['panel']==panel]
        result['panels'][panel]=dict(changed=len(part),stats=total([s for r in part for s in r['slots']]))
    old,new=result['panels']['round039']['stats']['old'],result['panels']['round039']['stats']['new']
    assert (old['right'],old['nonbasic'],new['right'],new['nonbasic'])==(940,645,851,558)
    for r in pairs:
        stats=total(r['slots'])
        result['cases'].append(dict(panel=r['panel'],index=r['index'],degree=r['degree'],extra=r['extra'],
          old=stats['old'],new=stats['new'],joins=[dict(slot=j['arrival'],phase=j['phase'],role=j['role'],
          faults=j['policy'],issues=j['old']['issues'],hold=[j[k]['mode'] for k in ('old','new')],
          held_past=[bool(j[k]['has_successor'] and j[k].get('end',0)>j[k]['stop']) for k in ('old','new')],
          right=[r['slots'][j['arrival']][k]['right'] for k in ('old','new')],
          nonbasic=[r['slots'][j['arrival']][k]['nonbasic'] for k in ('old','new')]) for j in r['joins']]))
    (HERE/'results.json').write_text(json.dumps(result,indent=1)+'\n')
    print('Totals',result['overall']['whole'])
    for name,row in result['overall']['slots'].items():
        print(name,row['slots'],row['old'],row['new'])
    for name,row in result['overall']['joins_by_type'].items():print(name,row)


if __name__=='__main__':
    main()

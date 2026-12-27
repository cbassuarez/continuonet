"""Account for every emitted RH attack and its observed rank, including tied-through releases."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,OUT,panels,READER,sha

BASIC={'place','resolution','spread'}
ROLES=['prefix','approach','arrival','outgoing','other']
VERSIONS=[42,43,44]


def contour(pitches,principal):
    if len(pitches)<2:return 'single'
    if len(pitches)==2:return 'pair'
    if pitches[0]!=principal or pitches[-1]!=principal:return 'open'
    if not all(abs(a-b) in (1,2) for a,b in zip(pitches,pitches[1:])):return 'closed_leap'
    if len(pitches)==3:return 'neighbor'
    if len(set(pitches))==2:return 'alternation'
    return 'closed_run'


def rank_groups(p,r,i):
    s=r['structure'][i]
    line=p['voices'][i]
    assert line['slot']==i and line['grip']==s['voicing']
    t,z=[round(v*960) for v in (s['t'],s['t']+s['d'])]
    struck=[n for n in p['actions'] if n['hand']=='R' and n['i']==i]
    by={(n['m'],round(n['on']*960)):n for n in struck}
    assert len(by)==len(struck)
    expected=sorted((n['pitch'],n['tick'],n['end']) for n in r['rows']
                    if n['track']==2 and t<=n['tick']<z)
    groups=[]
    for rank,(path,principal) in enumerate(zip(line['strikes'],s['voicing'],strict=True)):
        if not path:continue
        events=[]
        for m,a,b in path:
            n=by.pop((m,a))
            end=round(n['end']*960)
            assert b==min(end,z)
            events.append((m,a,end,n['kind']))
        pitches=[e[0] for e in events]
        shape=contour(pitches,principal)
        source=sorted(set(e[-1] for e in events))
        degree=next((k for k,v in s['degrees'].items() if principal%12==v),None)
        groups.append(dict(rank=rank,pitch=principal,degree=degree,events=events,
                           shape=shape,labels=source))
    assert not by and sorted(e[:3] for g in groups for e in g['events'])==expected
    return groups


def inspect(p,r,i):
    s=r['structure'][i]
    t,z=[round(v*960) for v in (s['t'],s['t']+s['d'])]
    keys=rank_groups(p,r,i)
    log=p['voices'][i]
    prior=p['voices'][i-1] if i else {}
    reserved=[key for key in ('reserved28','reserved29') if key in prior]
    anchors=[n['pitch'] for n in r['rows'] if n['track']==2 and n['tick']<t<n['end']]
    events=[e for g in keys for e in g['events']]
    return dict(grip=s['voicing'],reserved=reserved,carry=anchors,bass=s['b'],action=log['action'],
                close07=log.get('close07',{}).get('result')=='played',
                omitted=i in p['omit'],prior=log.get('prior'),groups=keys,
                lower=[v for v in r['rows'] if v['track']!=2 and t<=v['tick']<z],
                n=len(events),plain=sum(e[-1] in BASIC for e in events),
                occupied=len(keys),groups2=sum(len(g['events'])>=2 for g in keys),
                groups3=sum(len(g['events'])>=3 for g in keys),extra=len(events)-len(keys))


def sequence():
    labels={n:json.loads((OUT/f'labels{n}.json').read_bytes()) for n in VERSIONS}
    count=Counter()
    for name,index,cfg,rec in panels():
        key=f'{name}-{index}'
        group={n:l[key] for n,l in labels.items()}
        for n,r in rec.items():
            assert group[n]['midi']==r['midi']
        slots=rec[44]['recognized']
        assert all(r['recognized']==slots for r in rec.values())
        count[name]+=1
        for i,s in enumerate(rec[44]['structure']):
            assert all({k:v for k,v in r['structure'][i].items() if k!='voicing'}==
                       {k:v for k,v in s.items() if k!='voicing'} for r in rec.values())
            role='prefix' if i<slots[0] else 'approach' if i in slots else 'arrival' if i-1 in slots else 'outgoing' if i-2 in slots else 'other'
            data={n:inspect(group[n],r,i) for n,r in rec.items()}
            passed=rec[42]['by_join'][str(i-1)] is True if role=='arrival' else None
            yield dict(panel=name,index=index,slot=i,role=role,old_ok=passed,data=data,
                       same_grip=data[42]['grip']==data[44]['grip'],
                       same_lower=data[42]['lower']==data[44]['lower'],
                       keyboard=cfg['cfg']['instrument'],degree=cfg['degree'])
    assert count=={'unseen':6,'transfer':9}


def count(rs):
    def totals(n):
        return [r['data'][n] for r in rs]
    keys=['n','occupied','extra','groups2','groups3','plain']
    def patterns(r,n):
        return {(g['rank'],tuple(e[0] for e in g['events']))
                for g in r['data'][n]['groups'] if len(g['events'])>1}
    out=dict(slots=len(rs),same_grip=sum(r['same_grip'] for r in rs),
             same_lower=sum(r['same_lower'] for r in rs),
             same_pattern=sum(len(patterns(r,42)&patterns(r,44)) for r in rs),
             lost=sum(max(r['data'][42]['n']-r['data'][44]['n'],0) for r in rs),
             gained=sum(max(r['data'][44]['n']-r['data'][42]['n'],0) for r in rs))
    for k in keys:
        out[k]=[sum(x[k] for x in totals(n)) for n in VERSIONS]
    assert all(m==a+b for m,a,b in zip(out['n'],out['extra'],out['occupied'],strict=True))
    return out


def compare(rs):
    total=count(rs)
    roles={k:count([r for r in rs if r['role']==k]) for k in ROLES}
    arr=[r for r in rs if r['role']=='arrival']
    arrivals={key:count([r for r in arr if fn(r)]) for key,fn in {
        'previously_ok':lambda r:r['old_ok'],'previously_missed':lambda r:not r['old_ok'],
        'same_grip':lambda r:r['same_grip'],'other_grip':lambda r:not r['same_grip']}.items()}
    old=[g for r in arr for g in r['data'][42]['groups'] if len(g['events'])>1]
    old_types=Counter(g['shape'] for g in old)
    degrees={k:dict(groups=sum(g['degree']==k for g in old),
                    extra=sum(len(g['events'])-1 for g in old if g['degree']==k))
             for k in ['3','5','8']}
    source=Counter('+'.join(g['labels']) for g in old)
    status=[]
    for n in VERSIONS:
        latest=[r['data'][n] for r in arr]
        status.append(dict(reserved=sum(bool(x['reserved']) for x in latest),
            root_only=sum(len(x['carry'])==1 and x['carry'][0] in x['grip'] and
                          x['carry'][0]%12==x['bass']%12 for x in latest),
            close07=sum(x['close07'] for x in latest),
            omitted=sum(x['omitted'] for x in latest),prior=sum(bool(x['prior']) for x in latest),
            multi_host=sum(x['groups2']>=2 for x in latest),
            multi_position=sum(x['groups2']>0 for x in latest),
            all_basic=sum(x['n']==x['plain'] for x in latest)))
    return dict(overall=total,by_role=roles,arrival=arrivals,earlier_shapes=old_types,
                earlier_sources=source,earlier_degrees=degrees,arrival_status=status)


def main():
    rs=list(sequence())
    out={name:compare([r for r in rs if r['panel']==name]) for name in ('unseen','transfer')}
    assert out['unseen']['overall']['n']==[908,824,826]
    assert out['transfer']['overall']['n']==[1114,1070,1062]
    assert len(rs)==395
    for panel in out.values():
        for v in panel['by_role'].values():
            assert v['n'][2]-v['n'][0]==v['gained']-v['lost']
    local=OUT/'slots.json'
    local.write_text(json.dumps(rs,sort_keys=True,allow_nan=False)+'\n')
    result=dict(order=VERSIONS,slots_sha256=sha(local.read_bytes()),**out)
    (HERE/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    for name,v in out.items():
        print(name,v['overall'])
        for k,q in v['by_role'].items():print(k,q['n'],q['extra'],q['groups2'],q['groups3'])
        print('status',v['arrival_status'],'shapes',v['earlier_shapes'],'degrees',v['earlier_degrees'])


if __name__=='__main__':
    main()

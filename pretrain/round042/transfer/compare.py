"""Paired evidence for the continuation arm of the ordinary R042 comparison."""
from collections import Counter
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import source,audit,prefix,moment,sequence,start,BASE_PIN
from run import DATA,HERE,FREEZE,encode,sha,init

ENTRY=('free','plain','ornament')


def blocked(stage,n):
    events={n}
    for c in stage['cadences']:events.update((c['approach'],c['arrival']))
    for k in stage['required']:events.update((k,k+1))
    for row in stage['movements']:events.update((row['event'],row['event']+1))
    return {j for j in events if j<=n}


def pitches(stage,j):
    return [m for x,y,m in sequence(stage,j)]


def check_offers(log,job,stage,target,h):
    from r027 import memory27
    n=job['width']
    if not log:return []
    assert log['reference']==stage['midi']
    offers=log['offers']
    assert [v['event'] for v in offers]==sorted(set(v['event'] for v in offers))
    checked=[]
    for item in offers:
        j=item['event']
        assert 0<j<n and j==item['slot'] and j not in stage['omit']
        assert not blocked(stage,n).intersection([j-1,j,j+1])
        assert stage['structure'][j]['d'] in (.5,1,2)
        history=h[:n+j][-16:]
        lag=next(k for k in (16,8) if len(history)>=k and history[-k]['written']==h[n+j]['written'])
        xs=[r['x'] for r in history]
        assert item['lag']==n==lag and item['depth']==len(history)
        assert int(xs[-lag][0]+.5)==item['cue']
        assert abs(memory27.score(xs,lag,'full')-item['delta'])<1e-10
        assert ENTRY[item['baseline']]==stage['voice'][j]['entry14']
        row=target['voice'][j]
        scores={}
        if log['status']!='accepted' or j==log['event']:assert 'draw42' in row
        if 'draw42' in row:
            draw=row['draw42']
            assert item['baseline']==max(range(3),key=draw.__getitem__)
            for mode in ('full','recent','timing','prior-muted','cue-muted'):
                d=memory27.score(xs,lag,mode)
                tilted=[draw[0],draw[1]-d/2,draw[2]+d/2]
                scores[mode]=max(range(3),key=tilted.__getitem__)
            assert scores['full']==item['choice']
        checked.append(dict(**item,matched_draw=scores,attempted=any(a['event']==j for a in log['attempts'])))
    switched=[v['event'] for v in offers if v['choice']!=v['baseline']]
    probes=log['attempts']
    assert len(probes)<=2 and [v['event'] for v in probes]==switched[:len(probes)]
    if log['status']=='accepted':
        assert probes[-1]['event']==log['event'] and 'reason' not in probes[-1]
    else:
        assert len(probes)==min(len(switched),2) and all('reason' in v for v in probes)
    return checked


def same(a,b):
    return all(a[k]==b[k] for k in ('midi','source_fingers','emitted','fingers','timeline','digest',
                'contacts','clock','cadences','movements','structure','scheduled','owed','resolved','pause',
                'registration','omit','seed','closed','cut','prior','required','history'))


def pair(i,job,p,q,h,x):
    assert i==p['index']==q['index']
    n=job['width']
    first,old=p['stages']
    current,new=q['stages']
    assert same(first,current) and not current['extra'].get('memory42',{}).get('offers')
    assert old['prior']==new['prior']==current['digest']
    assert h[:n]==x[:n]
    log=new['extra'].get('memory42')
    label=(log or {}).get('status','no draw')
    offers=check_offers(log,job,old,new,h)
    result=dict(index=i,design=job['design'],width=n,instrument=job['jobs'][0]['instrument'],
                status=label,offers=offers,attempts=(log or {}).get('attempts',[]),
                prior_same=True,refusal_change=first['refusals']!=current['refusals'] or old['refusals']!=new['refusals'],
                mode_change=first['mode']!=current['mode'] or old['mode']!=new['mode'])
    if label!='accepted':
        assert same(old,new)
        return result
    j=log['event']
    site,=[c for c in offers if c['event']==j]
    assert site['choice']!=site['baseline'] and site['matched_draw']['full']==site['choice']
    assert new['voice'][j]['entry14']==ENTRY[site['choice']]
    for k in ('prior','clock','cut','pause','registration','structure','seed','cadences','required','owed','resolved','omit','closed'):
        assert old[k]==new[k],k
    assert blocked(old,n)==blocked(new,n)
    assert prefix(old,j)==prefix(new,j)
    assert h[:n+j]==x[:n+j]
    assert [v for v in old['contacts'] if v['track']!=2]==[v for v in new['contacts'] if v['track']!=2]
    for k in blocked(old,n):assert moment(old,k)==moment(new,k)
    earlier,later=pitches(old,j),pitches(new,j)
    assert earlier==log['before'] and later==log['after'] and earlier!=later
    assert all(old[k]!=new[k] for k in ('midi','emitted','fingers','timeline'))
    assert log['activity']==[int(v[n+j]['x'][0]+.5) for v in (h,x)]
    past=lambda a:[v for v in a['contacts'] if v['tick']<start(a,j)]
    assert past(old)==past(new)
    changed=[k for k in range(j,n) if sequence(old,k)!=sequence(new,k)]
    return dict(result,event=j,lag=n,from_entry=ENTRY[site['baseline']],to_entry=ENTRY[site['choice']],
                cue=site['cue'],recent=[int(v['x'][0]+.5) for v in h[n+j-4:n+j]],
                activity=log['activity'],before=earlier,after=later,matched_draw=site['matched_draw'],
                target_changed=True,unchanged_earlier_keys=len(past(old)),
                protected=sorted(blocked(old,n)),changed_slots=changed,
                net_attacks=len(new['contacts'])-len(old['contacts']),delta=site['delta'],
                reference=old['midi'],midi=new['midi'])


def counts(rows,matches):
    offers=[o for r in rows for o in r['offers']]
    probes=[o for r in rows for o in r['attempts']]
    changed=[r for r in rows if r['status']=='accepted']
    controlled=[o for o in offers if o['matched_draw']]
    changes={m:sum(o['matched_draw'][m]!=o['baseline'] for o in controlled)
             for m in ('full','recent','timing','prior-muted','cue-muted')}
    switches=[dict(index=r['index'],**o) for r in rows for o in r['offers'] if o['choice']!=o['baseline']]
    pairs=dict(equal_recent=len(matches),both_offered=sum(all(r['offered']) for r in matches),
               same_prefix=sum(r['prefix'] for r in matches),
               same_prefix_both_offered=sum(r['prefix'] and all(r['offered']) for r in matches))
    return dict(returns=len(rows),status=Counter(r['status'] for r in rows),
                with_offer=sum(bool(r['offers']) for r in rows),offers=len(offers),
                parent_entries=Counter(ENTRY[o['baseline']] for o in offers),
                scored_parent_draws=len(controlled),changes_against_parent=changes,switches=switches,matches=pairs,
                different_draws=sum(o['baseline']!=o['choice'] for o in offers),attempts=len(probes),
                blocked=Counter(o['reason'] for o in probes if 'reason' in o),changed=len(changed),
                changed_designs=len(set(r['design'] for r in changed)),same=len(rows)-len(changed),
                net_attacks=sum(r['net_attacks'] for r in changed),changed_central=sum(r['activity'][0]!=r['activity'][1] for r in changed),
                refusals_changed=sum(r['refusal_change'] for r in rows),modes_changed=sum(r['mode_change'] for r in rows))


def main():
    player=Path(sys.argv[1]).resolve()
    jobs,old=source()
    baseline,controls,orig=audit(jobs,old)
    raw=(DATA/(player.name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['archive']==sha(player.with_suffix('.zip').read_bytes())
    assert doc['method']==sha((HERE/'run.py').read_bytes()) and doc['frozen']==FREEZE
    new=doc['results']
    candidate,current,actual=audit(jobs,new)
    init(player)
    matched=[]
    for k,(item,a,b) in enumerate(zip(jobs,old,new,strict=True)):
        row=pair(k,item,a,b,orig[k],actual[k])
        matched.append(row)
    changed=[v for v in matched if v['status']=='accepted']
    for r in controls:
        pair_rows=[matched[k] for k in r['indices']]
        j=r['event']
        r['near_protected']=[bool(blocked(old[k]['stages'][1],r['width']).intersection((j-1,j,j+1)))
                             for k in r['indices']]
        r['offered']=[any(v['event']==r['event'] for v in q['offers']) for q in pair_rows]
        r['accepted']=[q.get('event')==r['event'] for q in pair_rows]
    strict=[v for v in controls if v['prefix']]
    details=encode(dict(rows=matched,controls=controls,candidate_pairs=current))
    (DATA/(player.name+'-comparison.json')).write_bytes(details)
    pins=dict(baseline=BASE_PIN,archive=doc['archive'],candidate=sha(raw),capture=doc['method'],
              evaluate=sha(Path(__file__).read_bytes()),evidence=sha((HERE/'evidence.py').read_bytes()),
              details=sha(details),frozen=FREEZE)
    by={w:counts([r for r in matched if r['width']==w],[r for r in controls if r['width']==w]) for w in (8,16)}
    result=dict(player=player.name,pins=pins,baseline=baseline,candidate=candidate,
                overall=counts(matched,controls),by_width=by,strict_controls=strict,changed=changed)
    (HERE/(player.name+'.json')).write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    for x in ('overall','by_width','changed'):print(result[x])


if __name__=='__main__':main()

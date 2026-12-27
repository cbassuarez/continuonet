"""Read the completed requests. Count contacts, crossings and missing comparisons separately."""
from collections import Counter,defaultdict
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock as s

ENTRY=('free','plain','ornament')
CHANGES=('midi','upper','upper_pitch','upper_attacks','left','tempo','assignment','allocation','omission')


def gate(row):
    info=row['priority'].get('1')
    return ENTRY[info['k']] if info else row['entry']


def cross(a,b):
    x=Counter(attempted=1)
    x['declined']=int('decline' in a or 'decline' in b)
    if x['declined']:
        return x
    x['paired']=1
    for k in CHANGES:
        x[k]=int(a[k]!=b[k])
    x['fixed_clock_and_left']=int(x['upper'] and not x['tempo'] and not x['left'])
    pairs=list(zip(a['slots'],b['slots'],strict=True))
    x['new_family']=int(any(p['family']!=q['family'] for p,q in pairs))
    x['new_gate']=int(any(gate(p)!=gate(q) for p,q in pairs))
    x['new_probability']=int(any(p['pr']!=q['pr'] for p,q in pairs))
    x['slot_probs_changed']=sum(p['pr']!=q['pr'] for p,q in pairs)
    x['both_MR05_with_prob_change']=sum(p['pr']!=q['pr'] and '1' in p['priority']
        and '1' in q['priority'] for p,q in pairs)
    return x


def collect(pairs):
    total=Counter()
    for a,b in pairs:
        total.update(cross(a,b))
    return total


def sampled(a):
    """Use rounded logged probabilities only where the winning margin survives rounding."""
    import numpy as np
    c=Counter()
    for e in a.get('slots',[]):
        for head,log in e['priority'].items():
            p=np.asarray(log['pr'])
            rng=np.random.default_rng([a['cfg']['seed'],e['i'],14000+int(head)])
            g=rng.gumbel(size=len(p))
            k=log['k']
            if any((p[k]-.000005)*np.exp(g[k])<=(p[j]+.000005)*np.exp(g[j])
                    for j in range(len(p)) if j!=k):
                c['ambiguous']+=1
                continue
            assert int(np.argmax(p*np.exp(g)))==k
            c['head'+head]+=1
    return c


def native(rows):
    def get(*args,**kw):
        return rows[s.serial(s.config(*args,**kw))]
    comparisons={}
    titles={}
    for grid in s.LINES:
        for meter,arms in s.PAIRS.items():
            for left,right in (('unspecified',arms[0]),('unspecified',arms[1]),arms):
                for group,schools,seq in (('continuo',s.SCHOOLS[:1],s.SEEDS),('other',s.SCHOOLS[1:],s.SEEDS[:2])):
                    key=' '.join((grid,meter,group,left,right))
                    pairs=[(get(grid,meter,seed,school,left),get(grid,meter,seed,school,right))
                           for school in schools for seed in seq]
                    comparisons[key]=collect(pairs)
                    if left==arms[0] and group=='continuo':
                        titles[key]=[dict(seed=a['cfg']['seed'],first_contact_diff=next(p['i'] for p,q in
                                zip(a['slots'],b['slots']) if p['u']!=q['u']),
                                first_entry_diff=next((p['i'] for p,q in zip(a['slots'],b['slots'])
                                  if gate(p)!=gate(q)),None)) for a,b in pairs if a.get('upper')!=b.get('upper')]
        comparisons[grid+' meter']=collect((get(grid,'3/4',seed),get(grid,'6/8',seed)) for seed in s.SEEDS)
    for school in s.SCHOOLS[1:]:
        comparisons[school]=collect((get(grid,meter,seed),get(grid,meter,seed,school))
                        for grid in s.LINES for meter in s.PAIRS for seed in s.SEEDS[:2])
    for meter,arms in s.PAIRS.items():
        for control in (dict(florid=0),dict(light=[0,2,3,6,10]),dict(instrument='organ')):
            a,b=[get('quarter',meter,s.SEEDS[0],style=style,**control) for style in arms]
            comparisons[meter+' '+next(iter(control))]=collect([(a,b)])
            for r in (a,b):
                if 'slots' in r:
                    assert not any(v['pr'] for v in r['slots'] if v['i'] in r['omission'])
        comparisons[meter+' source neutral']=collect(
            (get('long',meter,i),get('long',meter,i,upper='meter')) for i in s.SEEDS[:2])
        for source in (['pachelbel-p43','bach-bwv582'] if meter=='3/4' else ['bach-bwv1031']):
            comparisons[source]=collect((get('long',meter,i,upper='meter'),get('long',meter,i,upper=source))
                                        for i in s.SEEDS[:2])
    comparisons['same triple']=collect((get('quarter','3/4',s.SEEDS[0],style=style),
                                       get('quarter',3,s.SEEDS[0],style=style))
                                      for style in ('unspecified','chaconne'))
    comparisons['same meter source']=collect((get('long','3/4',i,upper='pachelbel-p43'),
                                             get('long','3/4',i,upper='bach-bwv582')) for i in s.SEEDS[:2])
    schools={}
    for school in s.SCHOOLS:
        slots=[v for grid in s.LINES for meter in s.PAIRS for seed in s.SEEDS[:2]
               for v in get(grid,meter,seed,school).get('slots',[])]
        schools[school]=dict(slots=len(slots),priority=sum('1' in v['priority'] for v in slots),
                             gates=sum(len(v['pr'] or [])==3 for v in slots),
                             practice=Counter(v['family'] for v in slots if v['label']=='practice'))
    aliases={}
    baseline={}
    families=defaultdict(Counter)
    for grid in s.LINES:
        for meter in s.PAIRS:
            successes=[get(grid,meter,i) for i in s.SEEDS if 'slots' in get(grid,meter,i)]
            gates=[v for a in successes for v in a['slots'] if '1' in v['priority']]
            n=Counter(gate(e) for e in gates)
            n.update(verified=len(successes),slots=sum(len(a['slots']) for a in successes),
                     tilted=len(gates),rewritten=sum(gate(v)!=v['entry'] for v in gates))
            baseline[grid+' '+meter]=n
            for v in gates:
                families[gate(v)][v['family'] or '-']+=1
    replay=Counter()
    for r in rows.values():
        replay.update(sampled(r))
        cfg=r['cfg']
        if cfg['style'] not in ('unspecified','chaconne','passacaille','gigue','sicilienne'):
            assert 'decline' not in r
            matched=get('quarter',cfg['meter'],cfg['seed'],style=r['style'])
            assert matched['midi']==r['midi'] and r['slots']==matched['slots']
            aliases[cfg['style']]=r['style']
    declined=[dict(seed=r['cfg']['seed'],meter=r['cfg']['meter'],style=r['cfg']['style'],reason=r['decline'])
              for r in rows.values() if 'decline' in r]
    return dict(requests=len(rows),declined=declined,results=comparisons,first_change=titles,
                baseline=baseline,families=families,schools=schools,aliases=aliases,replayed=replay)


def same_prefix(a,b,i):
    cut=a['slots'][i]['tick']
    def prefix(r):
        return ([q for q in r['fingers'] if q['tick']<cut],[t for t in r['clock'] if t[0]<=cut])
    return prefix(a)==prefix(b)


def diagnostics(name,rows):
    import marginal
    data={}
    for d in map(json.loads,(s.OUT/(name+'.jsonl')).read_text().splitlines()):
        r=d['row']
        data[r['cfg']['meter'],r['cfg']['seed'],d['arm']]=r
    assert len(data)==48
    totals={}
    details=[]
    exposure={}
    for meter in s.PAIRS:
        c=Counter()
        direct=Counter()
        for seed in s.SEEDS:
            a=data[meter,seed,0]
            stock=rows[s.serial(a['cfg'])]
            assert a.get('midi')==stock.get('midi') and a.get('decline')==stock.get('decline')
            for v in a.get('slots',[]):
                log=v['diag']
                if log:
                    c['three_way']+=1
                    assert ENTRY[log['k']]==gate(v)
                if not log or not log['allow']:
                    continue
                c['allowed']+=1
                c['opening']+=int(v['i']==0)
                for k in ('close','other','holding','committed','strict'):
                    if k in log:
                        c[k]+=int(log[k])
                # Expected changes under one common draw per baseline site and direction.
                # This freezes baseline exposure, ignoring consequences of changed decisions.
                for arm in (1,-1):
                    c['expected_frozen']+=marginal.switch_probability(log['z'],
                        marginal.tilted(log['z'],arm*log['sign']))
            for arm in (1,-1):
                b=data[meter,seed,arm]
                diff=cross(a,b)
                direct.update(diff)
                if not diff['paired'] or not diff['midi']:
                    continue
                first=next((v['i'] for v in b['slots'] if v['diag'] and v['diag']['k']!=v['diag']['original']),None)
                info=dict(seed=seed,meter=meter,arm=arm,first=first,left_changed=diff['left'],
                          tempo_changed=diff['tempo'])
                if first is not None:
                    x,y=a['slots'][first],b['slots'][first]
                    log=y['diag']
                    comparable=bool(x['diag'] and x['diag']['z']==log['z'])
                    info.update(close=log.get('close'),held=log.get('holding'),earlier_same=same_prefix(a,b,first),
                        sampled=[ENTRY[log['original']],ENTRY[log['k']]],same_logits=comparable,
                        final_entries=[x['entry'],y['entry']],families=[x['family'],y['family']],
                        attacks=[x['n'],y['n']],heard=[x['heard'],y['heard']],
                        target_changed=x['attack']!=y['attack'] or x['pitch']!=y['pitch'])
                details.append(info)
        totals[meter]=direct
        exposure[meter]=c
    return dict(exposure=exposure,arms=totals,differences=details)


def main():
    pin=s.start()
    rows=s.load()
    assert set(rows)=={s.serial(c) for c in s.jobs()}
    report=dict(checkpoint=pin,native=native(rows),strict=diagnostics('tilt',rows),exploratory=diagnostics('wide',rows))
    (s.HERE/'results.json').write_text(s.serial(report,1)+'\n')
    print('Wrote results for',len(rows),'stock requests and 96 in-process diagnostics')


if __name__=='__main__':
    main()

"""Aggregate held-work audit. Discard measurements in memory after the report."""
from collections import Counter,defaultdict
from pathlib import Path
import json,sys
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import HERE,ROOT,extract,settled,support,ps

GROUPS={'training':{1,2,3},'004':{4},'005':{5},'evaluation':{4,5},'all':set(range(1,6))}


def q(values):
    x=sorted(values)
    def point(f):
        i=f*(len(x)-1)
        n=int(i)
        return round(x[n]+(i-n)*(x[min(n+1,len(x)-1)]-x[n]),4)
    return [point(f) for f in (.25,.5,.75)]


def times(rows,fields):
    if len(rows)<3:return {}
    return dict(ms={k:q(1000*r[k] for r in rows) for k in fields},
                fraction={k:q(r[k]/r['B'] for r in rows) for k in fields if k!='B'})


def subset(rows,name):
    return [r for r in rows if r['tag'][0] in GROUPS[name]]


def describe(rows):
    summary=dict(**support(rows))
    if not rows:return summary
    for k in ('manual','delayed','settled','down','last','into_fifth','chord','role','root','anticipatory',
              'operable','tight','top','first_auxiliary_overlap'):
        summary[k]=sum(r[k] for r in rows)
    for k in ('early_count','supports','cycle','bar','step'):
        summary[k]=dict(Counter(str(r[k]) for r in rows))
    summary.update(overlap_in=sum(r['gap1']<0 for r in rows),overlap_out=sum(r['gap2']<0 for r in rows),
                   long_return=sum(r['ret']>=.170 for r in rows),short_aux=sum(r['aux']<=.140 for r in rows),
                   still_at_one_fifth=sum(r['enter']>.2*r['B'] for r in rows),
                   no_other_late_attack=sum(r['others']==0 for r in rows),
                   played_with_floor=sum(r['operable'] and r['lift']>=.32*r['B'] for r in rows))
    if len(rows)<3:return summary
    summary.update(times(rows,('B','bass','host_sounding','lift','enter','aux','inter','again',
                               'ret','gap1','gap2','aux_typical','aux_total')))
    summary.update(release_relative={k:q(r[k]/r['bass'] for r in rows) for k in ('lift','aux','ret')},
                   return_during_bass_ms=q(1000*max(0,min(r['ret'],r['bass']-r['again'])) for r in rows),
                   host_above_bass=q(r['host'] for r in rows),upper_per_second=q(r['density'] for r in rows),
                   lift_after_joint_ms=q(1000*(r['lift']-r['joint']) for r in rows))
    return summary


def weights(rows):
    # Equal work then musician then take then measured occasion.
    groups=Counter(r['tag'] for r in rows)
    people=Counter(t[:2] for t in groups)
    pieces=Counter(w for w,p in people)
    out=[1/(len(pieces)*pieces[t[0]]*people[t[:2]]*groups[t]) for t in [r['tag'] for r in rows]]
    assert abs(sum(out)-1)<1e-8
    return out


def constants(train):
    def mid(key):
        total=0.
        for x,w in sorted((key(r),w) for r,w in zip(train,weights(train),strict=True)):
            total+=w
            if total>=.5-1e-12:return x
        raise AssertionError
    assert all(r['tag'][0] in GROUPS['training'] for r in train)
    return mid(lambda r:r['lift']/r['B']),mid(lambda r:r['aux'])


def clocks(train,held):
    assert not set(r['tag'][0] for r in train)&set(r['tag'][0] for r in held)
    modes=['fixed','pooled','exclude_musician','posthoc_quarters']
    weighted=weights(held)
    metrics={}
    for mode in modes:
        stats=defaultdict(float)
        feasible=Counter()
        for r,w in zip(held,weighted,strict=True):
            phase,aux={'fixed':(.32,.108),'pooled':constants(train),
                       'exclude_musician':constants([v for v in train if v['tag'][1]!=r['tag'][1]]),
                       'posthoc_quarters':(.50,.25*r['B'])}[mode]
            # Keep the 180 ms onset floor. The 32% term is the variable under study.
            lift=max(phase*r['B'],r['joint']+.180,.20*r['B'])
            enter=lift+.014
            again=enter+aux+.014
            for k,y in [('lift',lift),('enter',enter),('aux',aux),('again',again)]:
                stats[k+'_mae_ms']+=1000*w*abs(y-r[k])
                stats[k+'_bias_ms']+=1000*w*(y-r[k])
                feasible[k+'_earlier_or_shorter']+=int(y<r[k])
            enough=r['host_until']-again>=.170
            supports=r['late_support']>again
            feasible['room']+=int(enough)
            feasible['through']+=int(supports)
            feasible['both']+=int(enough and supports)
        metrics[mode]={**feasible,**{k:round(v,2) for k,v in stats.items()}}
    return dict(**support(held),modes=metrics)


def support_gate(rows):
    def ok(which):
        unit=support(subset(rows,which))
        n,sites,people=(30,10,3) if which=='training' else (10,3,2)
        return unit['n']>=n and unit['sites']>=sites and unit['players']>=people
    return {g:ok(g) for g in ('training','004','005')}


def report():
    rows,counts,sources,fragments=extract()
    audit=sum(list(counts.values()),Counter())
    assert audit['isolated']==len(rows)==sum(audit[k] for k in ('settled','early','released','solo'))
    positive=[r for r in rows if settled(r)]
    assert len(positive)==audit['settled']
    singles=[r for r in positive if r['cycle']==1]
    repeats=[r for r in positive if r['cycle']>=2]
    assert len({(r['tag'],r['site']) for r in rows})==len(rows)
    gates=dict(single=support_gate(singles),multiple=support_gate(repeats))
    assert all(not all(checks.values()) for checks in gates.values())
    train=subset(singles,'training')
    held=subset(singles,'evaluation')
    assert len(singles)==len(train)+len(held)
    phase,aux=constants(train)
    slices={'released':[r for r in rows if not r['sustained']],
            'early':[r for r in rows if r['sustained'] and not r['delayed']],
            'all_settled':positive,'two_supports':[r for r in positive if r['supports']>=2],
            'manual':[r for r in singles if r['manual']],
            'short_aux':[r for r in singles if r['aux']<=.140],
            'tight':[r for r in singles if r['tight']],
            'exposed':[r for r in singles if r['top']],
            'host_third_fifth':[r for r in singles if r['role']],
            'downbeat':[r for r in singles if r['down']],
            'other_beat':[r for r in singles if not r['down']],
            'on_or_after_bass':[r for r in singles if not r['anticipatory']]}
    for g in GROUPS:
        slices[g+'_single']=subset(singles,g)
        slices[g+'_repeated']=subset(repeats,g)
    def fragment_summary(batch):
        bounded=subset(fragments,batch)
        return dict(**support(bounded),two_supports=sum(r['supplied']>=2 for r in bounded),
                    **times(bounded,('B','lift','enter','aux','aux2','first','second','aux_to_host','cycle2')))
    out=dict(sources=sources,files={n:ps.digest(HERE/n) for n in
                      ['PLAN.md','SENSITIVITY.md','measure.py','report.py']},
             reference=ps.digest(ROOT/'pretrain/round038/answer38.py'),
             windows=dict(counts),totals=dict(audit),gates=gates,fit=False,
             summary={k:describe(v) for k,v in slices.items()},
             predeclared_pooled=dict(lift_fraction=round(phase,6),aux_ms=round(1000*aux,3)),
             diagnostic={group:clocks(train,subset(held,group)) for group in ('004','005','evaluation')},
             fragments={group:fragment_summary(group) for group in ('training','evaluation')})
    (HERE/'results.json').write_text(json.dumps(out,sort_keys=True,allow_nan=False,indent=1)+'\n')
    print(gates,len(singles),len(repeats),len(held))


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    report()

"""Independent MIDI analysis across complete realizations and fixed local edits."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
import os,json
import numpy as np
import play,keyaudit,ear10,ear12,assess10,voice12
from keybed import tick

CASES=assess10.PROMPTS
FIRST=139201
N=15
MODES=['division','v11','initial','meter']
def generate(c,mode):
    opts={'division':{},'meter':dict(depth=0),'initial':dict(params=np.zeros(len(voice12.AXES))),'v11':{}}[mode]
    return play.perform(**c,right='ensemble' if mode=='v11' else 'division',rh_options=opts)

def ctrl(p,q,i):
    a,b=[keyaudit.decode(assess10.encode(x))[0] for x in (p,q)]
    s=p['structure'][i];start,end=tick(s['t']),tick(s['t']+s['d'])
    def before(n):return sorted((u,min(v,start),m,h) for u,v,m,h in n if u<start)
    def row(n):return sorted((u,min(v,end),m) for u,v,m,h in n if h==2 and start<=u<end)
    assert before(a)==before(b)
    assert [x['mpb'] for x in p['trajectory'][:s['event']+1]]==[x['mpb'] for x in q['trajectory'][:s['event']+1]]
    first=row(a);second=row(b)
    result=dict(slot=i,identical_prefix=len(before(a)),same_pitch_order=[x[2] for x in first]==[x[2] for x in second],
       changed=first!=second,rhythm=[x[0] for x in first]!=[x[0] for x in second],
       count=len(first)!=len(second),actions=[first,second] if first!=second else None)
    return result

def sample(arg):
    name,seed=arg
    c=dict(CASES[name],seed=seed)
    runs={};reference=None
    for mode in MODES:
        try:
            p=generate(c,mode)
            data=assess10.encode(p)
            check=assess10.validate(data,p)
            assert check['cadential_gaps']==0
            if reference is None:
                reference=p['bass'];normal=p
            assert reference==p['bass']
            q=ear12.analyze(data);check.update(q['summary'])
            check.update(ear10.analyze(data)['summary'])
            v=p['voicelines']
            D=[r for r in v if r.get('type')=='diminution']
            assert all(r['division_verified'] for r in D)
            check.update(divisions=len(D),withdrawn=sum('withdrawn' in r for r in v),connected=sum(r['action']=='bind' for r in D),
                         eligibility=sum(r['timing']['eligible'] for r in D),inequality=sum(r['timing']['unequal'] for r in D),
                         accelerated=sum(bool(r['twice']) for r in D),rejected=sum('rejection' in r for r in v))
            # Track pulse volatility separately from written durations.
            periods=[event['mpb'] for event in p['trajectory']]
            check.update(pulse_change_microseconds=sum(abs(l-r) for l,r in zip(periods,periods[1:])),intervals=len(periods)-1)
            runs[mode]=dict(check)
        except Exception as err:
            raise RuntimeError((name,seed,mode,str(err)[:160])) from err
    opts=[i for i,r in enumerate(normal['voicelines']) if i and 'rhythm_forecast' in r and normal['voicelines'][i-1]['heard_beats']]
    control=None
    if opts:
        # Choose before examining the changed output. Hide the pulse
        # history from the fitted rhythm model only, at a single slot.
        i=int(np.random.default_rng([1916,seed]).choice(opts))
        q=play.perform(**c,rh_options=dict(meter_mask=[i]))
        assert assess10.validate(assess10.encode(q),q)['cadential_gaps']==0
        control=ctrl(normal,q,i)
    donors=[]
    for row in normal['voicelines']:
        if not row.get('twice'):continue
        i=row['slot'];src,r,lag=row['twice']
        other=play.perform(**c,rh_options=dict(source_mask=[[i,src,r]]))
        assert assess10.validate(assess10.encode(other),other)['cadential_gaps']==0
        change=ctrl(normal,other,i)
        line=normal['voicelines'][src]['strikes'][r]
        if len(line)<3:line=line+normal['voicelines'][src+1]['strikes'][r][:1]
        assert len(line)>=3
        heard=row['actual_ticks'][:3]
        actual={(m,x) for x,u,m,h in keyaudit.decode(assess10.encode(normal))[0] if h==2}
        assert all((m,x) in actual for m,x,u in line[:3])
        assert all((m,x) in actual for m,x in zip(row['keys'][:3],heard))
        assert len(heard)==3
        ratios=[(heard[j+1]-heard[j])/(line[j+1][1]-line[j][1]) for j in range(2)]
        change.update(source=src,rank=r,lag=lag,to_rank=row['rank'],ratios=ratios,
                      close=all(.5/1.22<=x<=.5*1.22 for x in ratios))
        donors.append(change)
    return dict(prompt=name,seed=seed,runs=runs,control=control,donors=donors)

def run():
    samples=[(key,s) for s in range(FIRST,FIRST+N) for key in CASES]
    results=[]
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS',4))) as pool:
        for row in pool.map(sample,samples):
            results.append(row)
            if len(results)%12==0:print('Checked',len(results),flush=True)
    totals={};comparisons={}
    for mode in MODES:
        s=Counter()
        for r in results:s.update(r['runs'][mode])
        totals[mode]=dict(s)
        print(mode,[s[k] for k in ('right','divisions','rhythm_cells','rhythm_landings','rhythm_replies','rhythm_repeats','rhythm_diminutions','inner_continued','weak')],flush=True)
    subset=[r['control'] for r in results if r['control']]
    control=dict(tests=len(subset),**{k:sum(v[k] for v in subset) for k in ('changed','rhythm','count','same_pitch_order')})
    probes=[d for v in results for d in v['donors']]
    donors=dict(tests=len(probes),changed=sum(v['changed'] for v in probes),
                rhythm=sum(v['rhythm'] for v in probes),close=sum(v['close'] for v in probes),
                close_changed=sum(v['close'] and v['changed'] for v in probes))
    ids=np.random.default_rng(345).integers(N,size=(5000,N))
    for mode in MODES[1:]:
        comparisons[mode]={}
        for key in ['rhythm_'+k for k in ('cells','subdivisions','runs','landings','replies','transformed','repeats','returns','diminutions')]+['inner_continued','top_continued','right']:
            def per(cond):
                r=[s['runs'][cond] for s in results]
                n=np.array([v[key] for v in r]).reshape(N,-1).sum(1)
                d=np.array([v['right'] for v in r]).reshape(N,-1).sum(1)
                return 1000*n[ids].sum(1)/d[ids].sum(1),n.sum()/d.sum()*1000
            x,u=per(MODES[0]);y,v=per(mode)
            comparisons[mode][key]=dict(difference=float(u-v),interval=np.quantile(x-y,[.025,.975]).tolist())
    conditional={}
    for key,op in [('replies','reply_opportunities'),('repeats','repeat_opportunities'),('returns','repeat_opportunities')]:
        draws={};estimates={};delta={}
        for cond in MODES:
            r=[s['runs'][cond] for s in results]
            def counts(measure):
                return np.array([v['rhythm_'+measure] for v in r]).reshape(N,-1).sum(1)
            n,d=counts(key),counts(op)
            draws[cond]=100*n[ids].sum(1)/d[ids].sum(1)
            estimates[cond]=float(100*n.sum()/d.sum())
        for cond in MODES[1:]:
            delta[cond]=np.quantile(draws[MODES[0]]-draws[cond],[.025,.975]).tolist()
        conditional[key]=dict(opportunity=op,percent=estimates,paired_difference_interval=delta)
    report=dict(conditional=conditional,prompts=CASES,count=N,first_seed=FIRST,totals=totals,controls=control,donors=donors,
        contrasts_per_1000_right_attacks=comparisons,method=ear12.METHOD,results=results)
    Path('results/assess12.json').write_text(json.dumps(report,indent=1))
    print(control,donors)
if __name__=='__main__':run()

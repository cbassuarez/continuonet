"""Confirm on untouched seed bundles. Independent MIDI rank detector,
verified hand assignments, and a separate audit of identified gestures."""
import json,os,traceback
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import assess10,ear13,play,keyaudit,substitution15,diagnose15,assess14
from ear10 import Key,ranks
from bisect import bisect_left

def grid(notes,tm,q):
    # No pitches, identities, role labels or figure boundaries from the
    # planner. Test each written bass interval, half/whole quarter, and
    # two-quarter unit against the actual attacks in one sounding rank.
    time=keyaudit.clock(tm)
    secs=lambda t:time(t)/(q*1e6)
    right=sorted(Key(secs(t),secs(u),p,t) for t,u,p,h in notes if h==2)
    bass=sorted(t for t,u,p,h in notes if h==0)
    windows=set(zip(bass,bass[1:]))
    for width in [q//2,q,2*q]:
        windows.update((t,t+width)for t in range(0,max(n[1]for n in notes)-width+1,width))
    total=Counter();found=[]
    for rank,keys in ranks(right).items():
        on=[k.tick for k in keys]
        for a,b in sorted(windows):
            i=bisect_left(on,a);j=bisect_left(on,b)
            if j-i!=5:continue
            pos=[(x-a)/(b-a)for x in on[i:j]]+[1.]
            gaps=[y-x for x,y in zip(pos,pos[1:])]
            total['midi_windows']+=1
            if (max(abs(x-l/5)for l,x in enumerate(pos))<=.06 and
                min(gaps)>=.115 and max(gaps)<=.29):
                total['midi_fifths']+=1
                found.append([rank,a,b,on[i:j],[k.pitch for k in keys[i:j]]])
    return total,found

def audit(p,mode):
    data=assess10.encode(p)
    ns,tm,q=keyaudit.decode(data)
    checks=assess10.validate(data,p)
    assert not checks['cadential_gaps']
    totals,examples=diagnose15.metrics(p)
    totals['fixed_finger_rejections']=totals.pop('unfingerable')
    if 'fingering'in p:
        rows=p['fingering']['assignments']
        assert substitution15.verify(ns,tm,q,rows)
        totals.update(assignments=len(rows),transfers=sum('transfer'in r for r in rows),
                      regrouped=sum('group15'in r for r in p['voicelines']),
                      withdrawals=sum('withdrawals15'in r for r in p['voicelines']),
                      earlier=sum(len(r.get('earlier15',[]))+len(r.get('lifts15',[]))for r in p['voicelines']))
        for r in p['voicelines']:
            if 'fork'in r:assess14.checkrow(ns,r)
            if 'keys' in r:
                for l,(m,t) in enumerate(zip(r['keys'],r['onsets'])):
                    assert any(h==2 and z==m and (x==t or l==0 and x<t<y) for x,y,z,h in ns),(l,t,m)
        totals['no_fingering']=0
    else:totals['no_fingering']=int(not substitution15.solve(ns,tm,q)['passed'])
    stats,found=grid(ns,tm,q)
    totals.update(stats);totals.update(checks)
    return dict(stats=totals,examples=examples,grid=found)
def one(arg):
    group,name,seed,mode=arg
    opts={'early_gate':dict(compete15=False)}
    cfg=dict(assess10.PROMPTS[name],seed=seed,right='practice'if mode=='v14'else 'hands',rh_options=opts.get(mode,{}))
    try:
        p=play.perform(**cfg);row=audit(p,mode)
        row.update(name=name,seed=seed,mode=mode,group=group)
        return row
    except Exception as err:
        print(name,seed,mode,traceback.format_exc()[-890:],flush=True);raise
def main():
    jobs=[(k,name,s,mode)for k,first,n,modes in [('original',418201,15,['v15','v14']),('fresh',670311,10,['v15','early_gate','v14'])]
            for s in range(first,first+n)for name in assess10.PROMPTS for mode in modes]
    results=[];totals=defaultdict(lambda:defaultdict(Counter))
    with ProcessPoolExecutor(int(os.environ.get('WORKERS','5'))) as pool:
        for r in pool.map(one,jobs):
            results.append(r);totals[r['group']][r['mode']].update(r['stats'])
            if len(results)%30==0:print(len(results),flush=True)
    comparisons={}
    for group,sums in totals.items():
        for mode,s in sums.items():print(group,mode,{k:s[k] for k in ('right','scales','scale_land','alternations','five_in_slot','five_even','midi_fifths','no_fingering','weak')})
        for base in sorted(set(sums)-{'v15'}):
            vals={}
            for mode in ('v15',base):
                stats=defaultdict(Counter)
                for r in results:
                    if r['group']==group and r['mode']==mode:stats[r['seed']].update(r['stats'])
                vals[mode]=np.array([[z['scales'],z['scale_land'],1000*z['scales']/z['right'],z['alternations']] for z in stats.values()])
            delta=vals['v15']-vals[base];n=len(delta)
            boot=delta[np.random.default_rng(311).integers(n,size=(6000,n))].mean(axis=1)
            comparisons[group+'_'+base]=dict(per_six_prompt_bundle=delta.mean(0).tolist(),interval=np.quantile(boot,[.025,.975],axis=0).tolist())
    payload=dict(totals=totals,paired_columns=['scales','landings','runs per thousand right-hand attacks','alternations'],
                 paired=comparisons,rows=results)
    Path('results/assess15.json').write_text(json.dumps(payload,indent=1,allow_nan=False))
if __name__=='__main__':main()

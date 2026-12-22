"""Matched full performances on new seeds. Verify route interventions
against MIDI, including the releases of the accompanying voices."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import os,json
import numpy as np
import assess13,assess10,assess12,play,voice14,keyaudit,train14
PROMPTS=assess10.PROMPTS
FIRST=418201
N=15
MODES={'continuo':{},'v13':{},'untrained':dict(w14=np.zeros(len(voice14.AXES))),
    'couperin':dict(school='couperin'),'diruta':dict(school='diruta'),
    'santamaria':dict(school='santamaria'),'flat_exit':dict(school='couperin',without_exit=True),
    'no_timing':dict(school='couperin',without_time=True)}
def checkrow(notes,r):
    f=r['fork'];n=f['prefix'];m=r['keys'];ticks=r['onsets']
    assert all(any(t==a and p==q and h==2 for a,b,q,h in notes)for p,t in zip(m,ticks))
    assert m[n-1]==f['principal']
    assert all(x==y for x,y in zip(m[:n-2],m[2:n]))
    delta=np.diff(m[n-2:]);name=f['chosen']
    assert name in f['names'] and (len(delta)==1 if name=='space' else
         len(delta)==3 and m[-1]==m[n-1] if name=='back' else
         len(delta)>=3 and (np.all(delta>0) or np.all(delta<0)))
    if r['family']=='tremblement':assert m[0]>m[1] and n%2==0
    if r['family']=='tremolo':
        assert name=='space' and n==9 and m[0]<m[1]
        assert abs(sum(r['timing']['prefix_gaps'])-.5*f['span'])<.006
    if 'handoff'in r:
        x=r['handoff']
        assert x['release']>ticks[n-1] and x['landing']==ticks[-1]
        assert any(b==x['release'] and q==m[-1]==x['key'] and h==2 for a,b,q,h in notes)
def notes(p):return keyaudit.decode(assess10.encode(p))[0]
def compare(p,q,i):
    a,b=[x['voicelines'][i]for x in (p,q)]
    t=a['onsets'][a['fork']['prefix']-1]
    prefix=lambda x:sorted((u,min(v,t),m,h)for u,v,m,h in notes(x) if u<=t)
    assert a['fork']['chosen']!=b['fork']['chosen']
    assert a['rank']==b['rank'] and a['fork']['prefix']==b['fork']['prefix']
    assert prefix(p)==prefix(q)
    assert p['bass']==q['bass']
    ctrl=assess12.ctrl(p,q,i)
    assert ctrl['changed']
    changed=sum(u['voicing']!=v['voicing'] for u,v in zip(p['structure'][i+1:],q['structure'][i+1:]))
    return dict(slot=i,past=len(prefix(p)),until=t,choices=[a['fork']['chosen'],b['fork']['chosen']],
        changed_grips=changed,handoff=any('handoff' in r for r in [a,b]))
def count(p):
    d=Counter(assess13.audit(p))
    midi=notes(p)
    for i,r in enumerate(p['voicelines']):
        if 'entry14' in r:
            d['entry_'+r['entry14']]+=1
        for line in r['strikes']:
            for j in range(3,len(line)):
                a,b,c,f=line[j-3:j+1]
                if a[0]==c[0] and b[0]==f[0] and abs(a[0]-b[0]) in (1,2):
                    d['alternating_rank_lines']+=1
                    if 'fork'in r:d['fork_rank_lines']+=1
                    break
        if 'fork' not in r:continue
        checkrow(midi,r)
        x=r['fork'];size=len(x['names'])
        d.update(['outcome_'+x['chosen'],'family_'+r['family'],'arity_'+str(size)])
        d.update('eligible_'+k for k in x['names'])
        if size>1:d['choice_'+x['chosen']]+=1
        if size==3:d['three_way_'+x['chosen']]+=1
        if 'handoff' in r:d['handoffs']+=1
    return d
def one(args):
    name,seed=args
    cfg=dict(PROMPTS[name],seed=seed)
    runs={};probes={}
    for mode,opts in MODES.items():
        try:
            p=play.perform(**cfg,right='inflected' if mode=='v13' else 'practice',rh_options=opts)
            runs[mode]=count(p)
            if mode=='continuo':bass=p['bass']
            assert bass==p['bass']
            if mode not in ('couperin','continuo'):continue
            eligible=[i for i,r in enumerate(p['voicelines']) if len(r.get('fork',{}).get('names',[]))>1]
            if not eligible:continue
            rng=np.random.default_rng([seed,3991]);i=int(rng.choice(eligible))
            f=p['voicelines'][i]['fork'];alt=str(rng.choice([k for k in f['names'] if k!=f['chosen']]))
            q=play.perform(**cfg,rh_options=dict(opts,overrides=[[i,alt]]))
            count(q)
            if 'fork' not in q['voicelines'][i]:
                probes[mode]=dict(withdrawn=1);continue
            assert q['voicelines'][i]['fork']['chosen']==alt
            probes[mode]=compare(p,q,i)
        except Exception as err:raise RuntimeError((name,seed,mode,str(err)[:290])) from err
    # Same proxy as training, new seeds and six test prompts. The
    # independent measures above do not consult this proxy.
    pair=[]
    for w in (np.zeros(len(voice14.AXES)),voice14.learned()):
        pair.append(float(train14.episode((PROMPTS[name],seed,w,1))[0][0,0]))
    return dict(name=name,seed=seed,runs=runs,probes=probes,reward=pair)
def main():
    cases=[(key,seed)for seed in range(FIRST,FIRST+N) for key in PROMPTS]
    records=[]
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS','4'))) as pool:
        for rec in pool.map(one,cases):
            records.append(rec)
            if len(records)%15==0:print(len(records),flush=True)
    totals={};probes=Counter()
    for row in records:
        for k,p in row['probes'].items():
            if 'withdrawn' in p:probes['withdrawn']+=1;continue
            probes['verified']+=1;probes[k]+=1
            probes['handoff']+=int(p['handoff']);probes['changed_grips']+=int(p['changed_grips']>0)
    for mode in MODES:
        v=Counter()
        for row in records:v.update(row['runs'][mode])
        totals[mode]=v
        print(mode, [v[k]for k in ('entry_plain','arity_1','arity_2','arity_3','outcome_space','outcome_back','outcome_through','handoffs','ear_right','ear_scales','ear_alternations','weak')])
    pairs=np.array([r['reward'] for r in records])
    delta=pairs[:,1]-pairs[:,0]
    indices=np.random.default_rng(8942).integers(N,size=(5000,N))
    ci=np.quantile(delta.reshape(N,-1).mean(-1)[indices].mean(-1),[.025,.975])
    reward=dict(zero_vs_trained=pairs.mean(0).tolist(),difference=float(delta.mean()),
        seed_bootstrap=ci.tolist(),wins=int(sum(delta>1e-7)),losses=int(sum(delta< -1e-7)))
    print(probes,reward)
    Path('results/assess14.json').write_text(json.dumps(dict(first=FIRST,N=N,prompts=PROMPTS,
      totals=totals,probes=probes,records=records,reward=reward),indent=1,allow_nan=False))
if __name__=='__main__':main()

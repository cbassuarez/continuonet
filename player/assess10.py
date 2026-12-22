"""Paired fixed-prompt checks. MIDI register tests have no access to the planner."""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
import play,ear,ear10,assess8,sonority9,replay,keyaudit,verify,train10,record
from reinforce import ground
PROMPTS={
    'pair':ground('G','G2:53*3 D3:7*3',91,17),
    'ground':ground('C','C3:53*3 F2:53*3 G2:4-3*3 C3:53*3',101,13),
    'minor':ground('Em','E3:53*3 D3:6*3 C3:53*3 B2:5#3*3',96,14),
    'running':ground('F','F2:53*0.5 F2:53 F2:53*0.5 C3:53 D3:53*0.5 A2:6 Bb2:53*0.5 C3:53',94,14),
    'evaded':ground('Dm','D3:53*2 F3:6 G3:53*2 A2:5#3 Bb2:53*3 G2:53 A2:54 A2:5#3 D3:53*3',77,8),
    'six':ground('G','G2:53 B2:6 C3:53 D3:54 D3:53 G2:53',56,1)}
def encode(p):
    x=assess8.MemoryFile()
    record.midi(p,x,record.clock(p)[0],[(n['m'],round(n['on']*960),round(n['end']*960),0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions']])
    return x.data
def validate(data,p):
    n,tempo,ppq=keyaudit.decode(data)
    q=keyaudit.scan(n,tempo,ppq)
    assert q['passed'],q['violations'][:1]
    replay.hands(n)
    za=sonority9.analyze(data,p)
    audit=verify.inspect(p)
    s=za['summary']
    assert not za['alerts'],za['alerts'][:2]
    totals=Counter({k:s[k] for k in ('slots','explicit','missing','hard','weak','explicit_ms','covered_ms','resolutions')})
    totals.update({k:q['counts'][k] for k in ['under_145ms','reset_under_48ms','hammer_pairs','direct_single_repeats_500ms']})
    for event in p['cadential']['cadences']:
        t=round(event['beat']*ppq)
        for role,j,m,g in event['motions']:
            ok=any(h==2 and u==t and x==m for v,u,x,h in n) and any(h==2 and v==t and x==g for v,u,x,h in n)
            if not ok and p.get('right') in ('hands','clausula','graces','phrase','continuo','rules19','ornaments','reading'):
                # An explicit final hand exchange must preserve both pitches
                # at the exact boundary. Verify the whole left-hand octave.
                office=p['voicelines'][-1].get('left_octave15')
                if (office==g and t==round(p['structure'][-1]['t']*ppq) and
                        any(h==0 and v==t and x+12==g for v,u,x,h in n) and
                        any(h==1 and v==t and x==g for v,u,x,h in n) and
                        any(h==2 and u==t and x==m for v,u,x,h in n)):
                    ok=True
                    totals['left_octave_arrivals']+=1
            totals['cadential_steps']+=1
            totals['cadential_gaps']+=int(not ok)
    for j,log in enumerate(p['voicelines']):
        if log['action']!='bind':continue
        cut=log['onsets'][-1];prev,g=log['keys'][-2:]
        assert any(h==2 and v==cut and x==g for v,u,x,h in n)
        assert any(h==2 and x==prev and 0<=cut-u<=55 for v,u,x,h in n),(j,log)
        totals['verified_bridges']+=1
    return totals
def run(cfg,mode):
    p=play.perform(**cfg,right=mode)
    data=encode(p)
    totals=validate(data,p)
    examples=[(r,v) for r in p['voicelines'] for v in r.get('supports',[])]
    totals['support_choices']=len(examples)
    totals['support_protected']=sum(v['after']!=v['proposed'] for _,v in examples)
    totals['support_altered']=sum(abs(v['after']-v['before'])*p['trajectory'][p['structure'][r['slot']]['event']]['mpb']>=40000*960 for r,v in examples)
    a=ear10.analyze(data)
    totals.update(a['summary'])
    skyline=ear.analyze(data,p)
    totals.update({k:skyline['summary'][k] for k in ('moving','bars','develop','returns')})
    totals.update({k:v for k,v in p['corrections'].items() if k.startswith(('revoiced','figures_'))})
    totals['inner_continuations']=totals['inner_continued']+totals['inner_pass_continued']
    totals['top_continuations']=totals['top_continued']+totals['top_pass_continued']
    totals['exchanges']=totals['dialog_relaxed']+totals['dialog_pass']
    return totals,skyline['bass_attacks'],a['examples'].get('dialog',[])
def evaluate(n=20):
    modes=['coupled','local','untrained','v9'];bases={}
    conditions={}
    for mode in modes:
        rows=[];sums=Counter();strict=[]
        for k,c in PROMPTS.items():
            for seed in range(86370,86370+n):
                try:t,attacks,pairs=run(dict(c,seed=seed),mode)
                except BaseException:
                    print('Failed',k,mode,seed,flush=True)
                    raise
                if mode=='coupled':bases[k,seed]=attacks
                assert bases[k,seed]==attacks
                if pairs:strict.append(dict(prompt=k,seed=seed,exchange=pairs))
                sums.update(t);rows.append(dict(name=k,seed=seed,counts=dict(t)))
        conditions[mode]=dict(summary=dict(sums),rows=rows,strict=strict)
        print(mode,{k:sums[k] for k in ('right','inner_links','inner_chains','inner_continuations','top_continuations','exchanges','dialog','dialog_control','verified_bridges','cadential_gaps','weak','hard','moving','develop','returns')},flush=True)
    # Resample the same seed bundle across all prompts, never individual bars.
    idx=np.random.default_rng(12).integers(n,size=(5000,n))
    paired={}
    for mode in modes[1:]:
        paired[mode]={}
        for key in ('inner_links','inner_chains','inner_continuations','top_continuations','exchanges','dialog','right','moving','develop','returns'):
            def measure(kind,normalize):
                return np.array([r['counts'][key]/(r['counts']['right']/1000 if normalize else 1)
                    for r in conditions[kind]['rows']]).reshape(len(PROMPTS),n)
            for norm in (False,True):
                diff=(measure('coupled',norm)-measure(mode,norm)).mean(0)
                paired[mode][key+('_per_1000' if norm else '')]=dict(mean=float(diff.mean()),interval=np.quantile(diff[idx].mean(1),[.025,.975]).tolist())
    result=dict(prompts=PROMPTS,first_seed=86370,count_per_prompt=n,method=ear10.METHOD,conditions=conditions,paired=paired)
    Path('results/assess10.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':evaluate()

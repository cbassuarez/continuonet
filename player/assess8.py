"""Whole performances, frozen prompts and matched random streams.
The ear detector only sees the exported MIDI bytes, meter and pass lengths.
"""
from collections import Counter
from pathlib import Path
import numpy as np
import json,sys
import play,teach,record,ear,keyaudit
from reinforce import ground
HOLDOUT={
 'short':ground('Dm','D3:53*3 A2:5#3*3',94,17),
 'step':ground('F','F2:53*3 G2:6*3 A2:6*3 Bb2:53*3 C3:4-3*3 F3:53*3',108,10),
 'descending':ground('Gm','G3:53*3 F3:6*3 Eb3:53*3 D3:5#3*3',83,14),
 'fast':ground('D','D3:53*0.5 D3:53*0.5 A2:53 B2:53 G2:53 E3:6 A2:7',89,21),
 'long':ground('C','C3:53*3 G2:53*3 A2:53*3 F3:53*3 E3:6*3 D3:6*3 G2:7*3 C3:53*3',96,9)}
class MemoryFile:
    def write_bytes(self,data):self.data=data

def encode(env,kb,h):
    p=dict(**env.tag,plans=env.markers)
    notes=[(n['m'],n['a'],n['u'],0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in kb.notes]
    tempi=[(round(e['on']*960),0,q['mpb']) for e,q in zip(env.score,h)]
    obj=MemoryFile();record.midi(p,obj,tempi,notes)
    return obj.data,p

def run(sets=HOLDOUT,seeds=range(12301,12321),target='comparison8',
        controls=('recent','shuffle','imitation','intercept')):
    ref=json.load(open('results/training8.json'))['reference']
    import memory8 as mm
    constant=mm.fit(mm.training(mm.data()),intercept_only=True)-mm.weights()
    data={};bas={}
    for how in ('full',*controls):
        rows=[];out=Counter();mus=[];snips=[];counts=Counter()
        for name,cfg in sets.items():
            for seed in seeds:
                env=play.Env(**dict(cfg,seed=seed))
                kb,y,_,h=play.run(env,seed,play.selected(),memory=how,detail=True,
                        adjustment=constant if how=='intercept' else 0 if how=='imitation' else None)
                midi,meta=encode(env,kb,h)
                a=ear.analyze(midi,meta)
                if how=='full':bas[name,seed]=a['bass_attacks']
                else:assert bas[name,seed]==a['bass_attacks']
                cnt=a['summary'];out.update({k:v for k,v in cnt.items() if isinstance(v,int)})
                scores=teach.score(env,kb,y,ref);mus.append(scores)
                rows.append(dict(name=name,seed=seed,stats=cnt,values=scores.tolist()))
                for row in kb.memory.log:
                    counts.update(z['action'] for z in row['choices'])
                if how=='full' and a['examples']:
                    snips.append(dict(name=name,seed=seed,hit=a['examples'][0]))
        data[how]=dict(summary=ear._summarize(out),mean=np.mean(mus,axis=0).tolist(),operations=counts,records=rows,examples=snips)
        print(how,data[how]['summary'],np.round(data[how]['mean'],4),flush=True)
    tests={}
    for how in controls:
        a,b=data['full'],data[how]
        def matched(x,y):
            return [x['values'][0]-y['values'][0],x['stats']['return_rate']-y['stats']['return_rate'],
                x['stats']['adjusted_rate']-y['stats']['adjusted_rate']]
        delta=np.array([matched(x,y) for x,y in zip(a['records'],b['records'])]).reshape(len(sets),len(seeds),3)
        rng=np.random.default_rng(55679)
        intervals=np.quantile(delta.mean(0)[rng.integers(len(seeds),size=(5000,len(seeds)))].mean(1),[.025,.975],axis=0)
        tests[how]=dict(delta=delta.mean((0,1)).tolist(),low=intervals[0].tolist(),high=intervals[1].tolist(),
            wins=(delta>0).sum((0,1)).tolist(),ties=(delta==0).sum((0,1)).tolist(),
            by_prompt=dict(zip(sets,delta.mean(1).tolist())),diversity_ratio=a['mean'][-1]/b['mean'][-1])
        print(how,tests[how]['delta'],tests[how]['low'],tests[how]['high'],flush=True)
    result=dict(prompts=sets,conditions=data,comparisons=tests,
        axes=['whole return','MIDI late return rate','rate after subtracting the pitch-rotation null'],
        mean_axes=['reward','soprano','v7',*teach.AXES,'thread','effective'],ear=ear.METHOD)
    Path('results/'+target+'.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':run()
if __name__=='__main__':
    import challenge
    run(challenge.CASES,range(15401,15421),'unseen8')

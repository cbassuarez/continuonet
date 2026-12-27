"""Later editions. Reversals are retained at the work level, including very small groups."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit112 import *
def summary(base,new):
    gains={k:base['by'][k]['loss']-v['loss']for k,v in new['by'].items()}
    raw=np.array(list(gains.values()))
    rng=np.random.default_rng(11201)
    resampled=rng.choice(raw,size=(2000,len(raw))).mean(1)
    return dict(improved=int((raw>0).sum()),n=len(gains),per_work=gains,
        advantage=float(raw.mean()),observed_work_interval=np.quantile(resampled,[.025,.975]).tolist())
def check():
    locked=load(D/'lock.json')
    assert locked['values']==digest(D/'vectors.json')and locked['report']==digest(D/'fit112.json')
    names=load(D/'fit112.json')
    assert names['inputs']==inputs()
    weights0=load(D/'vectors.json')
    sets=dict(check=Data('check'),strict=Data('check',True))
    result={};admissions={}
    for task,pick in locked['choices'].items():
        scores=names['report'][task]
        m=pick['pick'];s=pick['shape']
        study=result[task]={}
        for key,data in sets.items():
            table=study[key]={}
            for mode,arr in weights0[task].items():
                vec=np.array(arr)
                table[mode]=measure(data,task,'bass'if mode=='constant'else mode,vec,True)
                scores[mode][key]=table[mode]
        increases=pick['shapePassed']and scores[s]['check']['all']['loss']<scores['density']['check']['all']['loss']
        chosen=m
        allowed=bool(m and (m=='density'or increases)and
            scores[m]['check']['all']['loss']<scores['bass']['check']['all']['loss']and
            scores[m]['check']['whole']['loss']<scores['bass']['check']['whole']['loss'])
        study['contrast']={}
        for arm in ('work','composer','check','strict'):
            w=study['contrast'][arm]=dict(shape=summary(scores['density'][arm],scores[s][arm]))
            if m:w['context']=summary(scores['bass'][arm],scores[m][arm])
        admissions[task]=dict(mode=chosen,eligible=allowed,shape=increases)
        print(task,admissions[task])
        for arm in sets:
            print(arm,{k:[round(r['all']['loss'],5),round(r['whole']['loss'],5)]for k,r in study[arm].items()})
    save('check112',dict(lock=digest(D/'lock.json'),reserved=digest(D/'check.json'),scores=result,trial=admissions))
if __name__=='__main__':check()

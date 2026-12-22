"""Matched-seed end-to-end tests on held-out and new bass progressions."""
import play,assess15,assess10,keyaudit,substitution15,sound19,panel19,sixth19,math,json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
NEW=dict(
 fall=dict(key='Am',text='A3:53*2 G3:6 F3:6 E3:6 D3:6 C3:6 B2:#6 A2:53*2 E3:5#3*2 A2:53*3',bpm=98),
 rise=dict(key='G',text='G2:53 A2:6 B2:6 C3:6 D3:6 E3:6 F#3:6 G3:53 D3:7 G2:53*3',bpm=85),
 arc=dict(key='F',text='F3:53*2 E3:6 D3:6 C3:6 D3:6 E3:6 F3:53 C3:4-3*2 F2:53*3',bpm=91),
 loop=dict(key='C',text='C3:53*2 B2:6 A2:6 G2:6 A2:6 B2:6 C3:53 G2:7',passes=5,finish='C3:53*3',bpm=84),
 short=dict(key='Dm',text='D3:53 E3:6 F3:6 G3:6 A2:5#3 D3:53*2',bpm=73))
def test(job):
    name,seed,right=job
    cfg=panel19.exercise() if name=='3.8'else NEW[name]
    try:
        p=play.perform(**dict(cfg,right=right,seed=seed,instrument='organ'if seed%4==0 else 'harpsichord'))
        data=assess10.encode(p);ns,tm,q=keyaudit.decode(data)
        a=assess15.audit(p,right)['stats']
        r=Counter({k:a[k]for k in ['hard','missing','weak','cadential_gaps','hammer_pairs','midi_fifths','assignments','slots']})
        r['rejected_grips']=len(p['fingering'].get('revoiced19',[]))
        sl=p['structure'];past=None;acc=[];previous_high=None
        for j,s in enumerate(sl):
            if s['role']!='6':
                past=None;continue
            t=round(s['t']*q);u=round((s['t']+s['d'])*q)
            y=sound19.fraction(ns,t,u,{s['degrees'][3],s['degrees'][6]})
            r['weak_joint']+=int(y<.20);r['joint']+=y;r['sixths']+=1
            if j in p.get('checkpoint19',{}).get('slots',[]):
                r['marked']+=1;r['weak_marked']+=int(y<.20)
            sample=t+.35*(u-t)
            high=max((m for x,z,m,h in ns if h==2 and x<=sample<z),default=None)
            v=s['voicing'];d=sixth19.doubled(s['b'],v)
            r['unison']+=len(set(v))==2
            if past is not None and abs(s['b']-sl[j-1]['b']) in (1,2):
                r['pairs']+=1;r['repeated']+=int(past==d)
                r['soprano_step']+=int(abs(v[-1]-sl[j-1]['voicing'][-1])in(1,2))
                r['wide']+=int(abs(v[-1]-sl[j-1]['voicing'][-1])>=5)
                if high is not None and previous_high is not None:
                    r['heard_pairs']+=1
                    r['heard_step']+=int(abs(high-previous_high)in(1,2))
                    r['heard_wide']+=int(abs(high-previous_high)>=5)
            past=d;previous_high=high;acc.append(d)
        if name=='3.8':
            t=sound19.inspect(ns,q)
            r['source_alerts']=len(t['alerts'])
            if t['alerts']:return dict(name=name,seed=seed,mode=right,audit=dict(r),doubled=acc,alerts=t['alerts'])
        return dict(name=name,seed=seed,mode=right,audit=dict(r),doubled=acc)
    except Exception as err:
        return dict(name=name,seed=seed,mode=right,failed=f'{err.__class__.__name__} {str(err)[:400]}')
def main():
    versions=['hands','rules19','continuo'];jobs=[(k,seed,v)for k in ('3.8',*NEW)for seed in range(39172,39184) for v in versions]
    with ProcessPoolExecutor(max_workers=5)as pool:rows=list(pool.map(test,jobs))
    failures=[r for r in rows if 'failed'in r];bad={(r['name'],r['seed'])for r in failures}
    print('failures',len(failures),failures[:2],flush=True);totals={}
    for v in versions:
        c=Counter();n=0
        for r in rows:
            if r['mode']==v and (r['name'],r['seed'])not in bad:
                c.update(r['audit']);n+=1
        totals[v]=dict(**c,n=n)
        print(v,n,dict(c))
    Path('results/assess19.json').write_text(json.dumps(dict(totals=totals,failures=failures,rows=rows),indent=1))
if __name__=='__main__':main()

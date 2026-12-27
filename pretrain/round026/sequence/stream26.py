"""Scoring rows and their preceding activity streams. Keep raw performance material local."""
from collections import defaultdict, Counter
import json,sys
from pathlib import Path
from statistics import median
from math import log2
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'pace'))
import pace
from pace import old


def streams():
    paired=pace.data()
    reports={(int(r['work']),r['player'],r['take'],r['event']):r for rows in paired.values() for r in rows}
    assert len(reports)==3887
    sys.path.insert(0,str(ROOT/'pretrain/microrhythm'))
    from observations import verify
    verify()
    from pair_scan import align
    midi=align.readzip(ROOT/'local/work/acord.zip')[1]
    cells=defaultdict(dict)
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as src:
        for r in map(json.loads,src):
            tag=r['work'],r['player'],r['take']
            cells[tag][r['position']]=r
    assert set(cells)==set(midi) and len(cells)==175
    histories={}
    targets=[]
    for tag in sorted(cells):
        seq=cells[tag]
        keys=midi[tag]
        held=histories[tag]={}
        acts={}
        count=0
        for i,r in sorted(seq.items()):
            if r['multi']:
                continue
            w=r['written']
            sc=old.model.written(w,r['quarter_offset'],r['meter'])
            prior=[]
            for j in range(i-1,max(-1,i-7),-1):
                if j not in seq:
                    break
                prior.append(seq[j]['seconds']/seq[j]['written'])
            pulse=median(prior) if prior else .7
            if all(k in acts for k in range(i-4,i)):
                match=reports.pop((*tag,i),None)
                last=[acts[k] for k in range(i-4,i)]
                cue=0.
                absent=-1
                if match:
                    absent=match['source_event']
                    assert last==match['recent'] and acts[absent]==match['old']
                    cue=acts[absent]-.5
                n=len(acts)-4-int(bool(match))
                activity=(count-sum(last)-(acts[absent] if match else 0)+1)/(n+2)
                if match:
                    assert abs(activity-match['rate'])<1.e-12
                x=old.model.features(w,r['quarter_offset'],r['meter'],last)
                x+=log2(pulse),log2(w*pulse)
                x+=activity,activity*sc[1],float(bool(match)),cue
                row=dict(tag=tag,work=tag[0],player=tag[1],take=tag[2],i=i,recent=last,x=x,
                         matched=bool(match),split=r['split'])
                targets.append(row)
            else:
                row=None
            # Information below is committed only after the current prediction.
            a,b=r['anchors']
            strikes=((keys[k][0],(keys[k][1]-r['on'])*1000) for k in range(a+1,b))
            y=old.model.activity(r['bass'],(r['end']-r['on'])*1000,strikes)
            held[i]=[float(y)-.5,*sc[1:],log2(r['seconds']/w)]
            acts[i]=y
            count+=y
            if row is not None:
                row['y']=y
                if row['matched']:
                    assert match['y']==y
    assert not reports
    return histories,targets


def matrices():
    sequences,targets=streams()
    train=[r for r in targets if r['split']=='train']
    y=old.values(train,'y')
    w=old.weights(train)*300
    x=old.values(train,'x')
    baseline={'recent':old.logistic(x[:,:9],y,w),'summary':old.logistic(x,y,w)}
    panels={}
    for split in ('train','dev','test'):
        rows=[r for r in targets if r['split']==split]
        tag=sorted(set(r['tag'] for r in rows))
        index={k:i for i,k in enumerate(tag)}
        n=len(tag)
        t=max(max(sequences[k]) for k in tag)+1
        events=np.zeros((t,n,5))
        mask=np.zeros((t,n,1))
        weights=np.zeros((t,n))
        response=np.zeros_like(weights)
        bias=np.zeros_like(weights)
        for k in tag:
            for j,v in sequences[k].items():
                mask[j,index[k]]=1
                events[j,index[k]]=v
        idx=tuple(np.array(a) for a in zip(*[(r['i'],index[r['tag']]) for r in rows]))
        weights[idx]=old.weights(rows)
        response[idx]=old.values(rows,'y')
        scores={k:old.values(rows,'x')[:,:len(b)]@b for k,b in baseline.items()}
        bias[idx]=scores['summary']
        panels[split]=dict(x=events,valid=mask,y=response,w=weights,b=bias,idx=idx,rows=rows,
                           scores=scores,info=dict(takes=n,supervised=len(rows),positive=int(response.sum()),
                           matched=sum(r['matched'] for r in rows),committed=int(mask.sum()),
                           sites=len({(r['work'],r['i']) for r in rows})))
    return baseline,panels


if __name__=='__main__':
    for k,p in matrices()[1].items():
        print(k,p['info'],p['x'].shape)

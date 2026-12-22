"""Extract observed continuations from real MIDI. Never infer an attack from a figure."""
from pathlib import Path
from lab13 import digest, write
from collections import Counter,defaultdict
from itertools import pairwise
from bisect import bisect_right
import boundary28 as model
import sys
ARCHIVE='4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'
def extract(split):
    import trajectories as tr
    assert digest(Path.cwd()/'acord.zip')==ARCHIVE
    scores,takes,raw=tr.inputs()
    keep={'train':{1,2,3},'dev':{4},'test':{5}}[split]
    stats=Counter();events=[];sources=defaultdict(Counter)
    for r in takes:
        w,p,t=r['piece'],r['player'],r['take']
        if w not in keep:continue
        stats['takes']+=1
        score=scores[w];notes=raw[w,p,t]
        seen=Counter((m,a)for m,a,d in notes if d>0)
        anchors=[(s['b'],g['t']) if seen[s['b'],g['t']]==1 else None for s,g in zip(score,r['groups'])]
        skip=set(anchors)
        assert len(score)==len(anchors)
        # Keep real temporal identity, including anticipations by the right hand.
        rh=sorted((round(1e6*a),round(1e6*(a+d)),int(m))for m,a,d in notes if d>0 and (m,a)not in skip)
        on=[a for a,z,m in rh]
        for i,(s,v)in enumerate(pairwise(score)):
            stats['bass_joins']+=1
            if not (anchors[i] and anchors[i+1] and s['do']is not None):stats['anchor']+=1;continue
            if len(s['parts'])!=1 or len(v['parts'])!=1:stats['split']+=1;continue
            a,b=(round(1e6*anchors[j][1])for j in (i,i+1))
            h=b-a
            if not 240000<=h<=4000000:stats['interval']+=1;continue
            # Use an observed later anchor to shorten the *outcome* window
            # only. Do not import that timing into the observation.
            horizon=min(210000,int(.45*h))
            if i+2<len(anchors)and anchors[i+2]:
                horizon=min(horizon,(round(1e6*anchors[i+2][1])-b)//2)
            if horizon<80000:stats['close']+=1;continue
            pcs,npcs=[set(f['parts'][0]['tones']) for f in (s,v)]
            if not pcs&npcs:stats['disjoint']+=1;continue
            before=bisect_right(on,a+int(h*model.POSITION))
            notes_before=[(m,(l-a)*1e-6,(u-a)*1e-6)for l,u,m in rh[:before] if u>a-1600000]
            obs=model.heard(s['b'],v['b'],pcs,npcs,s['d'],v['d'],s['accent'],v['accent'],h*1e-6,notes_before)
            if not obs:stats['no_current_key']+=1;continue
            # No release time or new attack beyond the cut enters obs.
            outcome=[];window=rh[:bisect_right(on,b+horizon)]
            for m in obs['available']:
                owners=[(l,u)for l,u,k in window if k==m and l<=a+int(h*model.POSITION)<u]
                if len(owners)!=1:break
                l,u=owners[0]
                again=[x for x,y,k in window if k==m and x>l]
                if again and again[0]<u-2000:break
                # A brief overhang alone does not prove that the finger stayed.
                if u>=b+min(90000,horizon) and not any(x<=b+min(90000,horizon)for x in again):kind='carry'
                elif again:kind='renew'
                elif b-25000<=u<b+min(90000,horizon):kind='border'
                else:kind='let_go'
                outcome.append(dict(key=m,label=kind,lift_us=u-b,
                      reentry_us=again[0]-b if again else None))
            if len(outcome)!=len(obs['available']):stats['overlap']+=1;continue
            if any(z['label']=='border'for z in outcome):stats['unclear']+=1;continue
            for z in outcome:
                key=z['label'];stats[key]+=1;sources[p][key]+=1
            stats['observations']+=1;stats['keys']+=len(outcome)
            stats['size'+str(len(outcome))]+=1
            if len(set(z['label']=='carry'for z in outcome))>1:stats['mixed']+=1
            events.append(dict(work=w,source=p,take=t,i=i,x=obs,y=outcome))
    print(split,stats)
    for j,(_,row) in enumerate(sorted(sources.items())):print(j,*(row[k]for k in ('carry','renew','let_go')))
    write('data/'+split+'.json.gz',events)
    write('study/'+split+'-observations.json',dict(counts=stats,sources=sources))
if __name__=='__main__':
    for split in sys.argv[1:]:extract(split)

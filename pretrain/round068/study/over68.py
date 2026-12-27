"""Can an upper note from before the last bass support a moving free part?"""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from itertools import combinations
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round054/terminal'))
import measure as src

def examine(notes,j,triad,width):
    bass,t,d=notes[j]
    line=sorted((round(1000*(a-t),3),m,round(1000*(a+u-t),3))
                for m,a,u in notes if m>=max(48,bass+3)and a+u>t)
    held=[r for r in line if r[0]<=-width and r[2]>=width]
    fresh=[r for r in line if r[0]>=0]
    stats=Counter(total=1,held=bool(held),early=any(-width<r[0]<0 for r in line))
    if len(held)!=1 or held[0][1]%12 not in triad:return stats
    stats['oneTone']+=1
    on,key,off=held[0]
    moving=[r for r in fresh if r[1]!=key and r[0]+18<=min(r[2],off)]
    def motion(rows):
        repeat=any(m==n and b-a>=146 and b-u>=49 for (a,m,u),(b,n,v)in combinations(rows,2))
        turn=any(z==x and 0<abs(y-x)<=2 and min(b-a,c-b)>=60 and c-a>=146 and c-u>=49
                 for (a,x,u),(b,y,v),(c,z,w)in zip(rows,rows[1:],rows[2:]))
        return Counter(repeat=int(repeat),turn=int(turn))
    events=motion(moving)
    stats.update(events)
    choices=[]
    for (a,m,u),(b,n,v) in combinations(moving,2):
        keys=sorted((m,n,key))
        if (m==n or keys[-1]-keys[0]>12 or m%12 not in triad or n%12 not in triad
                or min(u,v,off)<b+32):continue
        choices.append((b,a,m,n,keys.index(key)))
    if choices:
        b,a,m,n,rank=min(choices)
        stats.update(grip=1,complete=int(len({m%12,n%12,key%12})==3),spread=int(b-a>=48))
        stats[['low','middle','high'][rank]]+=1
        stats.update({'grip_'+k:v for k,v in events.items()})
    return stats

def run():
    totals={w:{tag:Counter() for tag in ('1','2','3','4','5','train','tests','all','manual')}for w in [60,120,240]}
    assert src.scan.digest(src.AZ)==src.scan.ARCHIVE
    assert src.scan.digest(src.ALIGN)=='ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f'
    scores={w:src.corpus.prepare(s,src.corpus.SIG[w])for w,s in src.corpus.scores(src.AZ).items()}
    original,raw,manual,full=src.align.readzip(src.AZ)
    for data in json.loads(src.ALIGN.read_bytes()):
        w,m,k=tag=data['piece'],data['player'],data['take']
        seq=scores[w];notes=raw[tag]
        e=seq[-1]
        assert original[w][e['id']][0]==e['b'] and (e['b']-seq[-2]['b'])%12==5
        ids,times=src.scan.verified(seq,data['groups'],notes)
        j=ids[-1]
        if j is None or sum(1 for p,a,d in notes if p==e['b'] and a==times[-1])!=1:continue
        assert notes[j][:2]==(e['b'],times[-1])or list(notes[j][:2])==[e['b'],times[-1]]
        if tag in manual:assert (e['id'],j)in manual[tag]
        triad=set(e['parts'][0]['tones'])
        assert len(triad)==3 and min(triad)>=0 and max(triad)<12
        for width,counts in totals.items():
            v=examine(notes,j,triad,width)
            for name in (str(w),'train'if w<=3 else'tests','all'):counts[name].update(v)
            if tag in manual:counts['manual'].update(v)
    for w,values in totals.items():
        assert values['all']['total']==173 and values['train']['total']==105 and values['manual']['total']==35
        print(w,values['all'])
    study=dict(pins={p.name:sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),D/'PLAN.md',Path(src.__file__)]},
               archive=src.scan.ARCHIVE,data=totals)
    (D/'counts.json').write_text(json.dumps(study,indent=1)+'\n')
if __name__=='__main__':run()

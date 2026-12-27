"""From the R040 paired material use only the unreserved first draft."""
from pathlib import Path
import sys,os,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inventory import BASE,L,D,STORE,sha,shape,pairs
os.chdir(BASE)
import reader,keyaudit,substitution15
import fingers45 as f
import numpy as np
OUT=D/'learn'

def samples(p,raw,ct):
    rows=p['fingering']['assignments']
    by={(r['tick'],r['pitch']):r for r in rows if r['track']==2}
    clock=keyaudit.clock(raw[1])
    assert raw[2]==960 and substitution15.verify(*raw,rows)
    for i,line in enumerate(p['voicelines']):
        grip=p['structure'][i]['voicing']
        for r,part in enumerate(line['strikes']):
            for k,(a,b,c) in enumerate(zip(part,part[1:],part[2:])):
                if a[0]!=c[0] or abs(b[0]-a[0]) not in (1,2) or a[2]>b[1] or b[2]>c[1]:continue
                ct['motifs']+=1
                selected=[by[x,m] for m,x,y in (a,b,c)]
                if any('transfer' in v for v in selected):
                    ct['transfer']+=1
                    continue
                notes=[(t['tick'],t['end'],t['pitch']) for t in selected]
                up=b[0]>a[0]
                teachers=tuple(f.orient(t['finger'],up) for t in selected)
                if teachers not in f.PATHS:
                    ct['unordered']+=1
                    continue
                if notes[-1][1]>round(960*(p['structure'][i]['t']+p['structure'][i]['d'])):
                    ct['across']+=1
                    continue
                if not notes[0][1]<=notes[1][0] or not notes[1][1]<=notes[2][0]:
                    ct['overlap']+=1
                    continue
                local,con=f.features(notes,r,grip,clock,f.contacts(rows,set(notes)))
                yield local,con,f.PATHS.index(teachers),(i,r,k)

def collect():
    order=lambda v:sha(json.dumps(v).encode())
    groups=sorted(set(shape(p['source']) for p in pairs()),key=order)
    split={g:0 if i<.6*len(groups) else 1 if i<.8*len(groups) else 2 for i,g in enumerate(groups)}
    X=[];Y=[];ids=[];seen=set();count=Counter();keys=[];where={}
    for n,pair in enumerate(pairs()):
        p=pair['source']
        group=shape(p)
        g=groups.index(group)
        if p['round022']['sha256'] in seen:
            count['duplicate_midi']+=1
            continue
        seen.add(p['round022']['sha256'])
        assert p['structure'][0]['cycle']==0
        raw=keyaudit.decode(pair['source_midi'])
        for local,con,y,(i,r,k) in samples(p,raw,count):
            X.append(local+con);Y.append(y);ids.append(g)
            keys.append((n,i,r,k))
            signature=tuple(local+con)
            where.setdefault(signature,set()).add(split[group])
    split_ids=[split[groups[g]] for g in ids]
    arrays=dict(X=np.asarray(X,np.float32),Y=np.asarray(Y,np.int32),group=np.array(ids),split=np.array(split_ids),
                keys=np.array(keys),local=np.array(len(local)))
    def name(i):return ['fit','dev','held'][i]
    meta=dict(inventory=sha((STORE/'index.json').read_bytes()),archive=sha(BASE.with_suffix('.zip').read_bytes()),
              groups=[dict(design=g,split=name(split[g]),n=ids.count(j)) for j,g in enumerate(groups)],
              unique_midi=len(seen),counter=count,exact_feature_cross=sum(len(v)>1 for v in where.values()),
              samples=len(X),dimensions=len(X[0]),local=len(local),split=Counter(map(name,split_ids)),
              digest={k:sha(v.tobytes()) for k,v in arrays.items()})
    (OUT/'split.json').write_text(json.dumps(meta,indent=1)+'\n')
    np.savez_compressed(L/'learn/turns.npz',**arrays)
    print(count,meta['split'],len(groups),len(seen),meta['exact_feature_cross'])

if __name__=='__main__':collect()

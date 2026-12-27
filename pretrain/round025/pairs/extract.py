"""Recover disjoint ACoRD upper contact groups and compare to the R022 three-key detector."""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round025/pairs'
R22=ROOT/'pretrain/round022/gesture'
SOURCE=ROOT/'local/round022/gesture/rows.jsonl'
WORK=ROOT/'local/work'
sys.path[:0]=[str(HERE),str(R22),str(ROOT/'pretrain/microrhythm')]
import pairs25 as law
import gesture22
from pair_scan import align,scores,bar_map,metric,verified,spans
import corpus

PIN='7c29769b84f1e339f532b9e5693b01ac4b99af494093e9f5e1a2fdb274847f70'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,doc):
    path.write_text(json.dumps(doc,indent=1,sort_keys=True,allow_nan=False)+'\n')


def extract():
    hashes=json.loads((R22/'results.json').read_bytes())['sources']
    assert all(digest(ROOT/k)==h for k,h in hashes.items()) and digest(SOURCE)==PIN
    hashes[str(SOURCE.relative_to(ROOT))]=PIN
    ref={(r['work'],r['player'],r['take'],r['position']):r
         for r in map(json.loads,SOURCE.read_bytes().splitlines())}
    assert len(ref)==5706
    archive=WORK/'acord.zip'
    bars=bar_map(archive)
    takes=json.loads((WORK/'aligned.json').read_bytes())
    raw=align.readzip(archive)[1]
    written={w:corpus.prepare(s,corpus.SIG[w]) for w,s in scores(archive).items()}
    assert len(takes)==len(raw)==175
    pairs=[]
    stream=defaultdict(list)
    audit=defaultdict(Counter)
    widths=defaultdict(lambda:defaultdict(Counter))
    for take in takes:
        w,p,n=tag=tuple(take[k] for k in ('piece','player','take'))
        seq,midi=written[w],raw[tag]
        ids,times=verified(seq,take['groups'],midi)
        bass_ids=set(ids)-{None}
        playable=dict(spans(seq,times))
        counts=audit[w]
        counts['takes']+=1
        ticks=[t for m,t,d in midi]
        assert ticks==sorted(ticks)
        off=[t+d for m,t,d in midi]
        tempo=[]
        used=set()
        for i,(a,end,q,length) in playable.items():
            counts['windows']+=1
            if i-1 not in playable:
                tempo=[]
            pulse=median(tempo[-6:]) if tempo else .7
            tempo.append((end-a)/length)
            bass=seq[i]['b']
            first=bisect_left(ticks,a-.060)
            hits=[j for j in range(first,bisect_right(ticks,min(a+.240,end-.061)))
                  if j not in bass_ids and midi[j][0]>=max(48,bass+3)]
            refrow=ref.pop((*tag,i),None)
            if len(hits)==3:
                keys,on,_=zip(*(midi[j] for j in hits))
                if len(set(keys))==3 and max(keys)-min(keys)<=12 and min(off[j] for j in hits)>=on[-1]+.032:
                    kind,width,_=gesture22.opening(keys,on)
                    assert hits==refrow['ids'] and kind==refrow['kind'] and width==refrow['width']
                    assert pulse==refrow['pulse'] and not set(hits)&used
                    stream[tag].append((i,3,kind,width))
                    used.update(hits)
                    counts['three']+=1
                else:
                    assert refrow is None
                continue
            assert refrow is None
            if len(hits)!=2:
                continue
            counts['two_candidates']+=1
            keys,on,_=zip(*(midi[j] for j in hits))
            if not 0<abs(keys[0]-keys[1])<=12:
                counts['bad_width_or_repeat']+=1
                continue
            if min(off[j] for j in hits)<on[-1]+.032:
                counts['not_overlapping']+=1
                continue
            prior=[j for j in range(first) if off[j]>a and j not in bass_ids and midi[j][0]>=max(48,bass+3)]
            if len(prior)==1 and min(keys)<midi[prior[0]][0]<max(keys):
                kind='compact' if on[-1]-on[0]<.048 else 'up' if keys[1]>keys[0] else 'down'
                last=max(a,on[-1])
                overlap=min(off[j] for j in [*prior,*hits])-last
                if overlap>=.032:
                    widths[w]['anticipated' if on[0]<a else 'post'][kind]+=1
                    if off[prior[0]]>=last+.080 and on[0]>=a:
                        widths[w]['post80'][kind]+=1
            if on[0]<a:
                counts['anticipatory']+=1
                continue
            contacts=[(midi[j][0],ticks[j]-a,off[j]-a) for j in [*prior,*hits]]
            if any(u<=t for m,t,u in contacts):
                counts['nonpositive']+=1
                continue
            info=law.observe(bass,end-a,contacts)
            if info is None:
                counts['ambiguous_or_rekey']+=1
                continue
            assert not info['early'] and not set(hits)&used
            used.update(hits)
            counts[info['status']]+=1
            counts['observed']+=1
            _,offset,_=metric(bars[w],q)
            x=law.context(bass,info['keys'],info['incoming'],length,pulse,offset==0)
            target=law.KINDS.index(info['kind'])
            pairs.append(dict(tag=tag,i=i,x=x,y=target,status=info['status'],alignment=take['source']))
            stream[tag].append((i,2,info['kind'],info['width']))
    assert not ref
    sizes={}
    for w in (1,2,3,4,5):
        work=[r for r in pairs if r['tag'][0]==w]
        sizes[w]=dict(sites=len({r['i'] for r in work}),takes=len({r['tag'] for r in work}))
        for name in ('all','free','inner','released','other'):
            group=[r for r in work if name=='all' or r['status']==name]
            sizes[w][name]={k:dict(n=len(batch),players=len({r['tag'][1] for r in batch}),
                sites=len({r['i'] for r in batch})) for j,k in enumerate(law.KINDS)
                if (batch:=[r for r in group if r['y']==j])}
    return pairs,stream,dict(inputs=hashes,audit=audit,support=sizes,sensitivity=widths)


if __name__=='__main__':
    rows,table,summary=extract()
    save(HERE/'inventory.json',summary)
    for w,report in summary['audit'].items():
        print(w,report,summary['support'][w]['inner'])

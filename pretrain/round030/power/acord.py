"""Descriptive sensitivity of the previous binary activity model on ACoRD streams."""
from collections import Counter,defaultdict
from math import fsum
from pathlib import Path
from statistics import mean,median
import sys,json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from base import HERE,ROOT,PINS,write,net
from marginal import coupled
sys.path.insert(0,str(ROOT/'pretrain/round026/sequence'))
import stream26


def collect():
    # streams() only assembles committed events. matrices() would refit the baseline.
    history,targets=stream26.streams()
    ref=json.loads((ROOT/'pretrain/round026/sequence/results.json').read_bytes())
    weights=ref['summary']['summary']
    earlier=json.loads((ROOT/'local/round025/returns/rows.json').read_bytes())['performed']
    old={(int(r['work']),r['player'],r['take'],r['event']):r for chunk in earlier.values() for r in chunk}
    assert len(old)==3887 and len(history)==175 and len(targets)==8586
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as file:
        cells={(c['work'],c['player'],c['take'],c['position']):c for c in map(json.loads,file)}
    states={}
    for tag,h in history.items():
        prior=states[tag]={}
        mem=net.History()
        for j in range(max(h)+1):
            prior[j]=mem.h[:]
            mem.advance(h.get(j))
    def written(cell):
        return tuple(cell[k] for k in ('bass','written','meter','quarter_offset','figures'))
    data=defaultdict(list)
    counts=defaultdict(Counter)
    for r in targets:
        tag,i,w=r['tag'],r['i'],r['work']
        h=history[tag]
        q=old.get((*tag,i))
        assert bool(q)==r['matched']
        base=fsum(a*b for a,b in zip(weights,r['x'],strict=True))
        for lag in (8,16):
            k=i-lag
            n=counts[w,lag]
            n['supervised']+=1
            if k<0:
                continue
            n['has_distance']+=1
            prev=q is not None and q['lag']==lag
            n['r025']+=int(prev)
            if k not in h:
                continue
            n['has_both']+=1
            same=written(cells[*tag,i])==written(cells[*tag,k])
            n['same_written']+=int(same)
            if any(j not in h for j in range(k,i)):
                n['resets']+=1
                # A missing intermediate observation resets both histories exactly.
                if n['resets']<=3:
                    seq=[h.get(j) for j in range(i)]
                    a=net.score(seq,lag,'full')
                    seq[k]=[-h[k][0],*h[k][1:]]
                    assert net.score(seq,lag,'full')==a
                continue
            part=[cells[*tag,j] for j in range(k,i+1)]
            if any(a['anchors'][1]!=b['anchors'][0] for a,b in zip(part,part[1:])):
                n['disconnected']+=1
                continue
            n['contiguous']+=1
            old_bit=int(h[k][0]+.5)
            def correction(flag):
                m=net.History()
                m.h=states[tag][k][:]
                m.advance([flag-.5,*h[k][1:]])
                for j in range(k+1,i):
                    m.advance(h[j])
                return m.prior()
            mem=net.History()
            mem.h=states[tag][i]
            pair=[None,None]
            pair[old_bit]=mem.prior()
            pair[1-old_bit]=correction(1-old_bit)
            # A cue-neutral update still includes its written values and pace.
            m=net.History()
            m.h=states[tag][k][:]
            m.advance(h[k],neutral=True)
            for j in range(k+1,i):
                m.advance(h[j])
            neutral=m.prior()
            if n['contiguous']%179==1:
                seq=[h.get(j) for j in range(i)]
                assert net.score(seq,lag,'full')==pair[old_bit]
                assert net.score(seq,lag,'cue-muted')==neutral
                seq[k]=[-h[k][0],*h[k][1:]]
                assert net.score(seq,lag,'full')==pair[1-old_bit]
                assert net.score(seq,lag,'cue-muted')==neutral
            z=[(0.,base+v) for v in pair]
            c=coupled(*z)
            data[w,lag].append(dict(site=i,player=tag[1],take=tag[2],manual=all(v['source']!='auto' for v in part),
                flag=old_bit,r025=prev,same=same,delta=pair[1]-pair[0],switch=c['switch'],
                neutral=coupled(z[old_bit],(0.,base+neutral))['switch']))
    return counts,data


def summarize(rows):
    if not rows:
        return dict(n=0)
    flags=defaultdict(set)
    for r in rows:
        flags[r['player'],r['site']].add(r['flag'])
    return dict(n=len(rows),sites=len({r['site'] for r in rows}),players=len({r['player'] for r in rows}),
        takes=len({(r['player'],r['take']) for r in rows}),manual=sum(r['manual'] for r in rows),
        old_active=sum(r['flag'] for r in rows),player_sites=len(flags),
        variable_player_sites=sum(len(z)>1 for z in flags.values()),
        delta=mean(r['delta'] for r in rows),negative=sum(r['delta']<0 for r in rows),
        binary_switch=mean(r['switch'] for r in rows),median=median(r['switch'] for r in rows),
        neutral=mean(r['neutral'] for r in rows))


def main():
    counts,data=collect()
    result={}
    for (w,d),n in sorted(counts.items()):
        rows=data[w,d]
        record=dict(counts=n,all=summarize(rows))
        for kind in ('manual','r025','same'):
            record[kind]=summarize([r for r in rows if r[kind]])
        result.setdefault(w,{})[d]=record
        print(w,d,len(rows),record['same'],flush=True)
    write(HERE/'acord.json',dict(pins=PINS,groups=result))


if __name__=='__main__':
    main()

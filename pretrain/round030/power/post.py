"""Post-hoc R030 accounting on saved rows. Does not invoke a player."""
from collections import Counter,defaultdict
from hashlib import sha256
from math import exp,fsum,inf
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE))
from marginal import coupled,tilted
from numpy.random import default_rng


def distribution(pairs):
    """Exact probability of k switched winners under one shared noise vector.

    In ratios x=E_plain/E_free and y=E_ornament/E_free of independent
    exponential times, density is 2/(1+x+y)^3. A gate boundary in y is
    min(O, x*O/P), where O and P are the odds against free. The winner
    below it is ornament. Above it, plain wins if x<P and free otherwise.
    Partition x at all possible crossings between rays and horizontal lines.
    """
    def odds(z):
        p,o=exp(z[1]-z[0]),exp(z[2]-z[0])
        return p,(0.,o),(o/p,0.)
    pieces=[(odds(a),odds(b)) for a,b in pairs]
    # Sum over fixed order cells. First integrate y, then x.
    values={v for pair in pieces for v in pair}
    cuts=sorted({0.,inf}|{p for p,_,_ in values}|
                {line[1]/ray[0] for _,line,_ in values for _,_,ray in values})
    mass=[0.]*(1+len(pairs))
    for lo,hi in zip(cuts,cuts[1:]):
        x=(lo+hi)/2 if hi<inf else 2*lo+1
        events=Counter()
        for first,last in pieces:
            a,b=[h if x>=p else r for p,h,r in (first,last)]
            assert first[0]>=last[0] and first[1][1]<=last[1][1]
            events[a]+=1
            if (x>=first[0])==(x>=last[0]):
                events[b]-=1
        def integral(line):
            m,h=line
            left=1+h+(1+m)*lo
            if hi==inf:
                return 1/((1+m)*left)
            return (hi-lo)/(left*(1+h+(1+m)*hi))
        current,tail=0,integral((0.,0.))
        for line in sorted(events,key=lambda t:t[0]*x+t[1]):
            below=integral(line)
            mass[current]+=tail-below
            current+=events[line]
            tail=below
        mass[current]+=tail
    assert min(mass)>=-1e-11 and abs(fsum(mass)-1)<1e-11
    marginal=fsum(coupled(a,b)['switch'] for a,b in pairs)
    assert abs(fsum(i*p for i,p in enumerate(mass))-marginal)<1e-11
    return mass


def load():
    source=HERE.parent/'results.json'
    raw=source.read_bytes()
    report=json.loads(raw)
    panels={p['key']:p for p in report['panels'] if p['key'].endswith('-cue')}
    targets={(t['key'],t['seed']):t for t in report['targets'] if t['key'] in panels}
    controls=[t for t in report['targets'] if t['key'].endswith('-control')]
    assert all(t['status']=='same activity' for t in controls)
    data=[]
    files=sorted((ROOT/'local/round030').glob('*-cue.json'))
    assert {f.stem for f in files}==set(panels) and len(files)==16
    for f in files:
        buf=f.read_bytes()
        item=json.loads(buf)
        key=f.stem
        ref=panels[key]
        assert sha256(buf).hexdigest()==ref['sha256']
        assert item['key']==key and item['lag']==ref['lag']
        assert item['item']['flags']==[0,1]
        assert [r['seed'] for r in item['rows']]==list(range(320001,320097))
        assert Counter(r['status'] for r in item['rows'])==ref['counts']
        for r in item['rows']:
            seed=r['seed']
            status=r['status']
            row=dict(seed=seed,lag=item['lag'],status=status)
            data.append(row)
            if status not in ('same','switch'):
                assert status in ('no free gate','source declined')
                continue
            gate=r['gate']
            noise=gate['noise']
            assert noise==default_rng([seed,1,14001]).gumbel(size=3).tolist()
            def win(z):
                return max(range(3),key=lambda j:z[j]+noise[j])
            assert win(gate['logits'])==gate['gate']
            pair=[tilted(gate['logits'],c) for c in r['corrections']]
            a,b=map(win,pair)
            assert [a,b]==r['winners'] and (a!=b)==(status=='switch')
            row.update(pair=pair,prob=coupled(*pair)['switch'])
            if a==b:
                continue
            t=targets.pop((key,seed))
            assert t['draw']==[a,b] and t['target']==item['lag']+1
            offered=all(p['status']=='offered' for p in t['replay'])
            assert offered==(t['status']!='withheld')
            if offered:
                assert [p['delta'] for p in t['replay']]==r['corrections']
            row.update(replay=t['status'],distinct=t['status']=='distinct')
    assert not targets
    return data,sha256(raw).hexdigest(),len(controls)


def table(rows):
    blocks=defaultdict(list)
    for row in rows:
        blocks[row['seed']].append(row)
    free=[r for r in rows if 'prob' in r]
    candidates=[r for r in rows if r['status']=='switch']
    distinct=[r for r in candidates if r['distinct']]
    expected_blocks=0.
    bins=Counter()
    for group in blocks.values():
        mass=distribution([r['pair'] for r in group if 'pair' in r])
        expected_blocks+=1-mass[0]
        bins.update(dict(enumerate(mass)))
    return dict(scheduled=len(rows),status=Counter(r['status'] for r in rows),
        eligible=len(free),expected=fsum(r['prob'] for r in free),
        candidates=len(candidates),outcomes=Counter(r['replay'] for r in candidates),
        both_offered=sum(r['replay']!='withheld' for r in candidates),distinct=len(distinct),
        seed_blocks=len(blocks),eligible_blocks=len({r['seed'] for r in free}),
        expected_switch_blocks=expected_blocks,actual_switch_blocks=len({r['seed'] for r in candidates}),
        distinct_blocks=len({r['seed'] for r in distinct}),
        expected_multiple_blocks=fsum(v for k,v in bins.items() if k>=2),
        actual_multiple_blocks=sum(v>=2 for v in Counter(r['seed'] for r in candidates).values()))


def main():
    rows,digest,controls=load()
    result=dict(results=digest,controls=controls)
    for tag in (8,16,'all'):
        result[str(tag)]=table([r for r in rows if tag=='all' or r['lag']==tag])
    # Equal inputs and duplicated, perfectly dependent opportunities.
    x=[.3,.9,-.5]
    pair=[tilted(x,c) for c in (-.3,.25)]
    assert abs(distribution([pair,pair])[2]-coupled(*pair)['switch'])<1e-13
    assert abs(distribution([(x,x)])[0]-1)<1e-13
    rendered=json.dumps(result,indent=1,allow_nan=False)
    (HERE/'post.json').write_text(rendered+'\n')
    print(rendered)


if __name__=='__main__':
    main()

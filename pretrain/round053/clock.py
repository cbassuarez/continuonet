"""Check the timing representation against the 175 measurements from R026."""
import math,sys,json
from pathlib import Path
from collections import defaultdict
from statistics import fmean
D=Path(__file__).resolve().parent
P=D.parent
ROOT=P.parent
sys.path.insert(0,str(P/'round042/power'))
import rows

def main(player):
    memory27,source=rows.install()
    for fn in ('track26.py','state.bin'):
        assert (player/'r027'/fn).read_bytes()==(rows.PLAYER/'r027'/fn).read_bytes()
    def scoring(directory):
        return (directory/'r027/memory27.py').read_text().split('def score(')[1]
    assert scoring(player)==scoring(rows.PLAYER)
    sys.path.insert(0,str(player))
    from r053.time53 import logtime,quarters
    history,targets=source.streams()
    b=rows.read('pretrain/round026/sequence/results.json')['summary']['summary']
    quantized=defaultdict(dict)
    maxerror=0.
    n=0
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as f:
        for row in map(json.loads,f):
            if row['multi']:continue
            tag=row['work'],row['player'],row['take']
            i=row['position']
            x=history[tag][i]
            d=row['written']
            y=[x[0],quarters(d),*x[2:4],logtime(row['seconds']/d)]
            maxerror=max(maxerror,*(abs(u-v) for u,v in zip(x,y,strict=True)))
            quantized[tag][i]=y
            n+=1
    assert maxerror<2**-37+1e-14
    stats=defaultdict(list)
    for r in targets:
        i,tag=r['i'],r['tag']
        j=i
        while j>i-16 and j-1 in history[tag]:j-=1
        intercept=math.fsum(v*w for v,w in zip(r['x'],b,strict=True))
        def forecast(block):
            x=intercept+memory27.score([block[tag][k] for k in range(j,i)],8,'full')
            prob=1/(1+math.exp(-x))
            loss=math.log1p(math.exp(x))-x*r['y']
            return prob,loss
        old,a=forecast(history)
        new,c=forecast(quantized)
        stats[r['split']].append((old,new,a,c))
    out=dict(takes=len(history),observations=n,max_error=maxerror,panels={})
    for label,items in stats.items():
        out['panels'][label]=dict(n=len(items),loss=[fmean(x[i] for x in items) for i in (2,3)],
            max_probability_error=max(abs(x-y) for x,y,*_ in items),
            switched=sum((x>=.5)!=(y>=.5) for x,y,*_ in items))
    print(out)
    assert all(not p['switched'] and p['max_probability_error']<1e-9 for p in out['panels'].values())
    (D/'clock.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

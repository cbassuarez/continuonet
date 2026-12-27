"""Selected-after-inspection contrasts. No training data or verdicts go to the reader."""
from collections import Counter,defaultdict
from hashlib import sha256
from math import log
from pathlib import Path
from statistics import mean
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare as c

KINDS=('all','novel','returning','other','apart')


def frequencies(k,sig,piano=True):
    raw=list(c.bars(k,sig,piano))
    groups={name:Counter() for name in KINDS}
    seen=set()
    for i,row in enumerate(raw):
        if not row:continue
        u,b=row
        if b is None or not b['low'] or not u['count']:continue
        name={(1,0):'first',(0,1):'second',(1,1):'both',(0,0):'neither'}[tuple(u['edge'][:2])]
        prior=[raw[i-lag][1]['low'] for lag in (4,8) if i>=lag and
               all(t and t[1] for t in raw[i-lag:i]) and raw[i-lag][1]['low']]
        groups['all'][name]+=1
        if u['shape'] not in seen:
            groups['novel'][name]+=1
        seen.add(u['shape'])
        if prior:groups['returning' if b['low'] in prior else 'other'][name]+=1
        if u['center']>b['center']:groups['apart'][name]+=1
    return groups


def held(counts,subset):
    rows={k:(v[subset]['first'],v[subset]['second']) for k,v in counts.items()}
    result={}
    for k,(a,b) in rows.items():
        if not a+b:continue
        g=c.STYLE[k]
        def estimate(title=None):
            groups=defaultdict(list)
            for j,(x,y) in rows.items():
                if c.NAME[k]==c.NAME[j] or title and c.STYLE[j]!=title or not x+y:continue
                groups[c.NAME[j]].append(x/(x+y))
            if groups:return (.5+sum(map(mean,groups.values())))/(len(groups)+1)
        obs=a/(a+b)
        def score(p):
            return [-(obs*log(p)+(1-obs)*log(1-p)),obs*(1-p)**2+(1-obs)*p*p]
        predictions=dict(coin=.5,pooled=estimate(),title=estimate(g),swapped=estimate('C' if g=='P' else 'P'))
        if None in predictions.values():continue
        result[k]=dict(first=a,second=b,p=predictions,loss={name:score(p) for name,p in predictions.items()})
    summary={}
    for g in 'CP':
        sub={k:v for k,v in result.items() if c.STYLE[k]==g}
        summary[g]={name:[c.average_by_artist({k:v['loss'][name][i] for k,v in sub.items()}) for i in (0,1)]
                    for name in ('coin','pooled','title','swapped')}
    return dict(used=list(result),by_work=result,average=summary)


def siciliano():
    keys=list(c.eligible('6/8','SG',False))
    comparison={}
    for k in c.CREDITS:
        if k in c.TRAIN:continue
        # Anonymous family test. No other anonymous example may enter the estimator.
        result=c.held(keys+[k],'6/8','SG',False,None)
        comparison[k]=result['works'][k]
    return comparison


def main():
    assert __debug__
    rows=list(c.eligible('3/4','CP',True))
    keys=[k for k in c.eligible('3/4','CP',False) if k not in c.NO_BASS]
    piano={k:frequencies(k,'3/4') for k in rows}
    vocal={**piano,c.P:frequencies(c.P,'3/4',False)}
    broader={k:frequencies(k,'3/4',False) for k in keys}
    out=dict(plan=sha256((HERE/'ENTRY.md').read_bytes()).hexdigest(),keyboard=piano,original=broader,
          other_meter={'5135608':frequencies('5135608','3/2'),'5912365':frequencies('5912365','4/4')},
          matched={n:held(piano,n) for n in KINDS},voice=held(vocal,'all'),
          mixed=held(broader,'all'),anonymous=siciliano())
    for k,v in piano.items():
        print(k,c.STYLE[k],dict(v['all']),[v['novel']['first'],v['novel']['second']],
              [v['returning']['first'],v['returning']['second']])
    print(out['matched']['all']['average'],out['voice']['average'])
    print([(k,v['used'],v['loss'].get('context'),v['loss'].get('title')) for k,v in out['anonymous'].items()])
    c.sources.write(HERE/'entry.json',out)


if __name__=='__main__':
    main()

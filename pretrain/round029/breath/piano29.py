"""All-key gaps at mapped piano returns. Access only the seven authorized mapped takes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean,median
from zipfile import ZipFile
import csv,io,json,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'pretrain/round024/closing'),str(ROOT/'local/pretrain/round-009')]
import returns
import keyfiles9

PINS={'pretrain/round024/closing/returns.py':'858ff592de16ae9d0ada17503913f714ec0135ba616cd4b1b05301dce97caf28',
      'pretrain/round024/closing/supplement.py':'5cc58aab2382973d901356d676330dbbb368b5c134f0322f853a98edd66b0216',
      'local/pretrain/round-009/keyfiles9.py':'221d856ac49b4218541e4cc532c2a6706a77e5a3468bc6ae3111b09aee746043',
      'local/pretrain/round-009/lab9.py':'87995204b0baacf7aa595463bbca5f42067c6f65788c28044f3a613781cbeef0',
      'local/pretrain/round-009/sources/asap.zip':'510857083c69ce8216a09d7b350119f34da4b4be88d2cb484d82312ba3cbfc54'}


def indices(v):
    labels=v.get('downbeats_score_map')
    if (not v['score_and_performance_aligned'] or not isinstance(labels,list)
            or len(set(labels))==len(labels) or not all(type(i)==int for i in labels)
            or len(v['midi_score_time_signatures'])!=1
            or labels[-3:]!=list(range(labels[-1]-2,labels[-1]+1))):
        return []
    assert len(labels)==len(v['performance_downbeats'])==len(v['midi_score_downbeats'])
    back=[i for i in range(1,len(labels)) if labels[i]<=labels[i-1]]
    if isinstance(returns.window(v,len(labels)-1,back),str):
        return []
    return [i for i in returns.jumps(labels) if not isinstance(returns.window(v,i,back),str)]


def measure(data,notes,j,early,late,src='performance'):
    t=data[src+'_downbeats'][j]
    beats=data[src+'_beats']
    i=beats.index(t)
    if i<3:
        return
    period=median((beats[k]-beats[k-1])*1000 for k in range(i-2,i+1))
    attack=min((a for a,b,*_ in notes if t-early/1000<=a<=t+late/1000),default=None)
    if attack is None:
        return
    off=max((b for a,b,*_ in notes if a<attack),default=None)
    if off is None:
        return
    gap=max(0,1000*(attack-off))
    return dict(gap_ms=gap,prior_period_ms=period,period_ratio=gap/period,
                offset_ms=(attack-t)*1000,brief=int(45<=gap<=250),long=int(gap>250))


def aggregate(items):
    if not items:
        return None
    return {k:mean(r[k] for r in items) for k in items[0]}


def report(rows):
    out={}
    for key in ('returning','near','same_prefix'):
        selected=[r for r in rows if r['returning'] and r[key]]
        groups=sorted(set(r['work'] for r in selected))
        def summarize(name):
            parts=[]
            for g in groups:
                ix=[r for r in selected if r['work']==g]
                parts.append(aggregate([aggregate([r[name] for r in ix if r['take']==t])
                                  for t in sorted(set(r['take'] for r in ix))]))
            return aggregate(parts)
        out[key]=dict(pairs=len(selected),groups=len(groups),comparator=summarize(key),
                      return_on_same_subset=summarize('returning'),
                      longer=sum(r['returning']['gap_ms']>r[key]['gap_ms'] for r in selected))
    return out


def main():
    for file,digest in PINS.items():
        assert sha256((ROOT/file).read_bytes()).hexdigest()==digest
    rows={'default':[],'narrow':[]}
    count=Counter()
    score_count=Counter()
    total=0
    with ZipFile(returns.ASAP) as z:
        base=z.namelist()[0]
        raw=json.loads(z.read(base+'asap_annotations.json'))
        names={r['midi_performance']:(r['composer'],r['title'],r['midi_score'])
               for r in csv.DictReader(io.StringIO(z.read(base+'metadata.csv').decode('utf8')))}
        for key,v in sorted(raw.items()):
            jumps=indices(v)
            if not jumps:
                continue
            who,title,score_file=names[key]
            assert who in ('Beethoven','Chopin','Haydn')
            total+=1
            notes,ppq,tracks,issues=keyfiles9.keyfile(z.read(base+key),'seconds')
            score,_,_,score_issues=keyfiles9.keyfile(z.read(base+score_file),'seconds')
            count.update(issues)
            score_count.update(score_issues)
            labels=v['downbeats_score_map']
            for j in jumps:
                same=[i for i in range(3,len(labels)) if labels[i-3:i]==labels[j-3:j]
                      and labels[i]==labels[j-1]+1]
                for name,early,late in [('default',75,120),('narrow',35,80)]:
                    def collect(indices):
                        estimates=[measure(v,notes,i,early,late) for i in indices]
                        if estimates and all(estimates):
                            return aggregate(estimates)
                    rows[name].append(dict(work=who+'/'+title,take=total,site=j,
                         score=measure(v,score,j,2,2,src='midi_score'),
                         returning=collect([j]),near=collect([j-1,j-2]),same_prefix=collect(same)))
    assert total==7 and len(rows['default'])==10
    output=dict(pins=PINS,takes=total,performance_issues=count,score_issues=score_count,rows=rows,summary={k:report(v) for k,v in rows.items()})
    print(total,count,[(k,len([r for r in v if r['returning']])) for k,v in rows.items()])
    (HERE/'piano.json').write_text(json.dumps(output,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()

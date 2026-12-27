"""An annotation-only return contrast. No recordings, scores or piano-trained parameters."""
from collections import Counter, defaultdict
import csv
import io
import json
from math import log
from statistics import mean
from zipfile import ZipFile

import closing24 as clock
import fit
from supplement import ASAP,PIN,beats


def jumps(labels):
    for i in range(3,len(labels)-2):
        if labels[i]+4>labels[i-1]+1:
            continue
        if labels[i-3:i]!=list(range(labels[i-1]-2,labels[i-1]+1)):
            continue
        run=list(range(labels[i],labels[i]+3))
        if labels[i:i+3]!=run or not any(labels[j:j+3]==run for j in range(i-3)):
            continue
        yield i


def window(record,target,back):
    # Cut a complete, aligned window at a known written downbeat.
    trimmed=dict(record)
    for src in ('midi_score','performance'):
        grid=record[src+'_beats']
        downs=record[src+'_downbeats']
        i=grid.index(downs[target])
        if i<10 or any(0<i-grid.index(downs[j])<10 for j in back):
            return 'overlap'
        trimmed[src+'_beats']=grid[i-10:i+1]
    return beats(trimmed)


def errors(item,m):
    plan,periods=item
    out={}
    for phase,distance in (('approach',1),('preparation',2)):
        i=len(plan)-1-distance
        pred=clock.predict(plan,i,periods[:i])
        assert pred['phase']==phase
        actual=periods[i]
        z=log(actual/pred['base'])
        e=z-m['offset'][phase]
        out[phase]=dict(relative=z,raw=abs(z),corrected=abs(e),coverage=abs(e)<=m['radius'][phase])
    return out


def average(items):
    return {k:mean(row[k] for row in items) for k in items[0]}


def aggregate(pairs):
    out={}
    for phase in ('preparation','approach'):
        works=[]
        for perfs in pairs.values():
            ret=average([average([r[phase] for r in returns]) for returns,last in perfs])
            final=average([last[phase] for returns,last in perfs])
            works.append(dict(returning=ret,final=final))
        result=out[phase]={}
        for site in ('returning','final'):
            avg=average([work[site] for work in works])
            result[site]={k:round(v,7) for k,v in avg.items()}
            result[site]['wins']=sum(work[site]['corrected']<work[site]['raw'] for work in works)
        result['broader_final']=sum(w['final']['relative']>w['returning']['relative'] for w in works)
        a,b=result['returning'],result['final']
        result['mae_equal_questions']=dict(neither=(a['raw']+b['raw'])/2,
            both=(a['corrected']+b['corrected'])/2,only_final=(a['raw']+b['corrected'])/2)
    return out


def main():
    assert fit.digest(ASAP)==PIN
    with ZipFile(ASAP) as z:
        base=z.namelist()[0]
        raw=json.loads(z.read(base+'asap_annotations.json'))
        names={row['midi_performance']:(row['composer'],row['title']) for row in
               csv.DictReader(io.StringIO(z.read(base+'metadata.csv').decode('utf8')))}
    m=clock.model()
    assert not m['enabled']
    stats=Counter()
    pairs=defaultdict(list)
    for k,v in sorted(raw.items()):
        labels=v.get('downbeats_score_map')
        if not v['score_and_performance_aligned'] or not isinstance(labels,list) or len(set(labels))==len(labels):
            continue
        stats['mapped']+=1
        if not all(type(i)==int for i in labels):
            stats['split_or_unclear']+=1
            continue
        if len(v['midi_score_time_signatures'])!=1:
            stats['changing_meter']+=1
            continue
        assert len(labels)==len(v['midi_score_downbeats'])==len(v['performance_downbeats'])
        if labels[-3:]!=list(range(labels[-1]-2,labels[-1]+1)):
            stats['final_run']+=1
            continue
        back=[i for i in range(1,len(labels)) if labels[i]<=labels[i-1]]
        closing=window(v,len(labels)-1,back)
        if isinstance(closing,str):
            stats['final_'+closing]+=1
            continue
        repeats=[]
        for i in jumps(labels):
            item=window(v,i,back)
            if isinstance(item,str):
                stats['jump_'+item]+=1
                continue
            repeats.append(errors(item,m))
        if not repeats:
            stats['no_jump']+=1
            continue
        pairs[names[k]].append((repeats,errors(closing,m)))
        stats['returns']+=len(repeats)
        stats['performances']+=1
    stats['works']=len(pairs)
    out=dict(counts=stats,groups=Counter(k[0] for k in pairs),results=aggregate(pairs) if pairs else {},
             plan=fit.digest(fit.HERE/'RETURNS.md'),source=PIN)
    fit.save(fit.HERE/'returns.json',out)


if __name__=='__main__':
    main()

"""Whole-composer tests for the re-entry of a written upper attack pattern."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import log
from pathlib import Path
from statistics import mean
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from collect28 import OUT,CREDITS,TRAIN,sources

P='6283456'
STYLE={k:v['groups'][2] for k,v in CREDITS.items()}
NAME={k:v['groups'][0] for k,v in CREDITS.items()}
ROLE={k:v['groups'][3] for k,v in CREDITS.items()}
DATA=json.loads((OUT/'features.json').read_bytes())
# A second staved part isn't necessarily a bass. Explicitly skip a second
# traverso, unison tablature, single parts and unlabeled anonymous parts.
NO_BASS={'6120398','5476201','4593716','96549','41569'}
LAGS=(4,8,3,5,7,9)


def bars(k,sig,piano):
    parts=DATA[k]['measures']
    keys=sorted(parts,key=lambda x:tuple(map(int,x.split('.'))))
    top=parts['5.1' if piano and k==P else '1.1']
    low=parts[keys[-1]] if len(keys)>1 and k not in NO_BASS else None
    for i,u in enumerate(top):
        b=low[i] if low else None
        if not isinstance(u,dict) or u['sig']!=sig or u['cut']:
            yield None
        else:
            if not isinstance(b,dict) or b['sig']!=sig or b['cut']:
                b=None
            yield u,b


def features(k,sig,piano=False):
    raw=list(bars(k,sig,piano))
    stats=Counter(eligible=sum(bool(x) for x in raw))
    pairs=[]
    for i,x in enumerate(raw):
        if x is None:continue
        u,b=x
        stats['sounding']+=int(u['count']>0)
        stats['lower']+=int(b is not None and b['low'] is not None)
        if b and b['low'] is not None:
            stats['together']+=u['edge'][0]
        stats['dotted']+=u['group'].count('d')
        stats['even']+=u['group'].count('e')
        for j,n in enumerate(u['pulse']):
            stats['total']+=n
            stats[str(j+1)]+=n
            stats['enter'+str(j+1)]+=u['edge'][j]
            stats['busy'+str(j+1)]+=int(n>1)
        if not u['count']:continue
        for lag in LAGS:
            if i<lag or any(r is None for r in raw[i-lag:i]):continue
            a,before=raw[i-lag]
            if not a['count']:continue
            direction='none'
            if b and before and b['low'] is not None and before['low'] is not None:
                direction='same' if b['low']==before['low'] else 'changed'
                if any(r[1] is None for r in raw[i-lag:i]):direction='none'
            pairs.append(dict(lag=lag,shape=int(u['shape']==a['shape']),
                pulse=int(u['pulse']==a['pulse']),high=int(u['high']==a['high']),
                edge=int(u['edge']==a['edge']),center=int(abs(a['center']-u['center'])>=5),
                direction=direction,exact=int(direction=='same' and b['exactlow']==before['exactlow']),
                busy=min(2,(a['count']-1)//len(a['pulse'])),gain=int(a['count']<u['count'])))
    return stats,pairs


def pairs(rows,metric='shape'):
    r=list(rows)
    return [sum(v[metric] for v in r),len(r)]


def report(k,sig,piano):
    stats,r=features(k,sig,piano)
    def table(vs):
        return {name:pairs(vs,name) for name in ('shape','pulse','edge','high','center','gain')} | dict(
          unchanged_low=pairs(x for x in vs if x['direction']=='same'),
          changed_low=pairs(x for x in vs if x['direction']=='changed'),
          exact_low=pairs(x for x in vs if x['exact']),
          changed_high=pairs(x for x in vs if not x['high']),
          high_when_shape=pairs((x for x in vs if x['shape']),'high'))
    return dict(attacks=stats,returning=table([x for x in r if x['lag'] in (4,8)]),
        nearby=table([x for x in r if x['lag'] not in (4,8)]),
        lag={n:pairs(x for x in r if x['lag']==n) for n in LAGS})


def eligible(sig,titles,piano):
    for k in TRAIN:
        if k not in CREDITS or STYLE[k] not in titles or sig not in CREDITS[k]['meters']:continue
        if piano and not (ROLE[k]=='keyboard' or k==P):continue
        yield k


def average_by_artist(d):
    groups=defaultdict(list)
    for k,value in d.items():groups[NAME[k]].append(value)
    return mean(mean(group) for group in groups.values()) if groups else None


def descriptive(report):
    out={}
    for arm in ('returning','nearby'):
        for name in report[next(iter(report))][arm] if report else []:
            values={k:v[arm][name] for k,v in report.items() if v[arm][name][1]}
            summ=average_by_artist({k:a/b for k,(a,b) in values.items()})
            out[name+'/'+arm]=dict(works=len(values),artists=len({NAME[k] for k in values}),
              mean=summ,raw=[sum(i[j] for i in values.values()) for j in (0,1)])
    return out


def held(keys,sig,titles,piano,mask):
    # One composer one vote at each backoff. Beta prior with two pooled
    # composer equivalents in each conditional. Never use a held artist.
    data={}
    for k in keys:
        data[k]=Counter((x['lag'],x['busy'],x['shape']) for x in features(k,sig,piano)[1]
          if x['lag'] in (4,8) and (mask is None or x['direction']==mask))
    result={}
    for held in keys:
        genre=STYLE[held]
        other,=set(titles)-{genre}
        def pooled(prior,g=None,l=None,b=None):
            by=defaultdict(list)
            for k,counts in data.items():
                if NAME[k]==NAME[held] or g and g!=STYLE[k]:continue
                den=num=0
                for (lag,busy,y),n in counts.items():
                    if l is not None and l!=lag or b is not None and b!=busy:continue
                    den+=n
                    num+=y*n
                if den:by[NAME[k]].append(num/den)
            if not by:return None
            return (2*prior+sum(map(mean,by.values())))/(2+len(by))
        totals=defaultdict(lambda:[0.,0.])
        nused=0
        for (lag,busy,y),n in data[held].items():
            base=pooled(.5)
            if base is None:continue
            control=pooled(base,l=lag,b=busy)
            if control is None:continue
            forecasts={'pooled':base,'context':control,'title':pooled(control,genre,lag,busy),
                       'swapped':pooled(control,other,lag,busy)}
            if None in forecasts.values():continue
            for name,p in forecasts.items():
                totals[name][0]+=-log(p if y else 1-p)*n
                totals[name][1]+=(p-y)**2*n
            nused+=n
        result[held]=dict(eligible=sum(data[held].values()),used=nused,
                    loss={k:[v/nused for v in row] for k,row in totals.items()})
    summary={}
    for genre in titles:
        rows={k:d for k,d in result.items() if STYLE[k]==genre and d['used']}
        summary[genre]=dict(works=len(rows),artists=len({NAME[k] for k in rows}),
          used=sum(r['used'] for r in rows.values()),
          loss={name:[average_by_artist({k:d['loss'][name][i] for k,d in rows.items()}) for i in range(2)]
                for name in ('pooled','context','title','swapped')})
    return dict(works=result,summary=summary)


def main():
    assert __debug__
    out={}
    for sig,titles,piano in [('3/4','CP',False),('3/4','CP',True),('6/8','SG',False),('12/8','SG',False)]:
        keys=list(eligible(sig,titles,piano))
        roles={k:report(k,sig,piano) for k in keys}
        label=sig+('-keyboard' if piano else '')
        out[label]=dict(roles=roles,
            summaries={g:descriptive({k:v for k,v in roles.items() if STYLE[k]==g}) for g in titles},
            held={str(mask or 'all'):held(keys,sig,titles,piano,mask) for mask in (None,'same','changed')})
        print(label,out[label]['held']['all']['summary'])
        for k in keys:
            r=roles[k]
            print(k,STYLE[k],NAME[k],r['returning']['shape'],r['nearby']['shape'],
                  r['returning']['unchanged_low'],r['returning']['changed_low'],r['returning']['changed_high'],
                  [r['attacks'].get(v,0) for v in ('dotted','even')])
    out['separate']={k:report(k,sig,False) for k,sig in [('5135608','3/2'),('5912365','4/4')]
                     +[(k,'6/8') for k in CREDITS if k not in TRAIN]}
    out['plan']=sha256((HERE/'PLAN.md').read_bytes()).hexdigest()
    out['sources']={k:dict(groups=v['groups'],license=v['license'],sha256=v['sha256'],
                role=DATA[k]['names'],url=v['url']) for k,v in CREDITS.items()}
    out['excluded']={'130554':'4/4 gigue, outside the compound meters'}
    sources.write(HERE/'written.json',out)


if __name__=='__main__':
    main()

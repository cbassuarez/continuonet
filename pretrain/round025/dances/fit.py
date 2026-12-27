"""Whole-composer cross-fitting on count tables, no score tokens or player imports."""
from collections import Counter,defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from math import log
from pathlib import Path
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dance25
from sources import OUT,write,usage

CUT={'density':(2,6),'renew':(6,8),'withdraw':(8,10),'dotted':(10,12)}
PAIR={'3/4':'CP','6/8':'SG','12/8':'SG'}
REPORT={}


def read():
    global INFO,BANK,GROUP,TRAIN,EXTERNAL
    INFO=json.loads((HERE/'sources.json').read_bytes())
    raw=(HERE/'counts.gz').read_bytes()
    assert sha256(raw).hexdigest()==INFO['compressed_sha256']
    BANK=json.loads(gzip.decompress(raw))
    GROUP={k:INFO['credits'][k]['groups'] for k in BANK}
    assert len({tuple(v[:2]) for v in GROUP.values()})==len(GROUP)
    TRAIN=tuple(k for k,v in GROUP.items() if v[0]!='couperin' and v[2] in 'CPSG')
    EXTERNAL=tuple(k for k,v in GROUP.items() if v[0]=='couperin')
    assert not set(TRAIN)&set(EXTERNAL)
    assert not set(BANK)&set(INFO['aliases'])
    assert all(not {r['a'],r['b']}<=set(BANK) for r in INFO['overlaps'])


def norm(c):
    total=sum(c)
    return [x/total for x in c]


def columns(rows):
    return [sum(col) for col in zip(*rows,strict=True)]


def average(rows):
    return [mean(col) for col in zip(*rows,strict=True)]


def losses(counts,p):
    y=norm(counts)
    return [-sum(v*log(x) for v,x in zip(y,p)),1+sum(x*x-2*x*v for v,x in zip(y,p))]


def average_work(rows):
    # Average examples within work, works within composer, then composers.
    artists=defaultdict(list)
    for k,p in rows.items():
        artists[GROUP[k][0]].append(p)
    if not artists:
        return {}
    return {name:average([average([v[name] for v in data]) for data in artists.values()])
            for name in next(iter(rows.values()))}


def table(task,version='all'):
    lo,hi=CUT[task]
    return {k:{(v[0],v[1]):v[lo:hi] for v in data[version] if sum(v[lo:hi])} for k,data in BANK.items()}


class Estimate:
    def __init__(self,task,version,train):
        self.targets=table(task,version)
        self.train=train
        self.width=4 if task=='density' else 2
        self.cache={}

    def estimate(self,meter,context=None,genre=None):
        key=meter,context,genre
        if key in self.cache:
            return self.cache[key]
        counts={}
        groups=defaultdict(list)
        for k in self.train:
            if genre and GROUP[k][2]!=genre:
                continue
            observed=[n for (sig,prev),n in self.targets[k].items()
                      if sig==meter and (context is None or context==prev)]
            if not observed:
                continue
            c=columns(observed)
            counts[k]=c
            groups[GROUP[k][0]].append(norm(c))
        if not groups:
            self.cache[key]=None
            return
        if context is None:
            prior=[1/self.width]*self.width
        else:
            ancestor=self.estimate(meter,context) if genre else self.estimate(meter)
            prior=[2*v for v in ancestor['p']]
        mass=columns([average(group) for group in groups.values()]+[prior])
        result=dict(p=norm(mass),works=len(counts),composers=len(groups),n=sum(map(sum,counts.values())))
        self.cache[key]=result
        return result

    def assess(self,k,paired=None):
        artist,_,genre,*_=GROUP[k]
        assert all(GROUP[j][0]!=artist for j in self.train)
        sums=defaultdict(lambda:[0.,0.])
        n_held=0
        n_missing=0
        n_fallback=0
        for (sig,prev),counts in self.targets[k].items():
            if prev=='-' or paired and (sig!=paired or genre not in PAIR[paired]):
                continue
            pooled=self.estimate(sig)
            if pooled is None:
                n_missing+=sum(counts)
                continue
            current=self.estimate(sig,prev)
            if current is None:
                n_fallback+=sum(counts)
                current=pooled
            forecasts=dict(meter=pooled,context=current)
            if paired:
                opposite,=set(PAIR[paired])-{genre}
                ours=self.estimate(sig,prev,genre)
                theirs=self.estimate(sig,prev,opposite)
                if not ours or not theirs:
                    n_missing+=sum(counts)
                    continue
                forecasts.update(title=ours,swapped=theirs)
            n=sum(counts)
            n_held+=n
            for key,estimate in forecasts.items():
                for j,v in enumerate(losses(counts,estimate['p'])):
                    sums[key][j]+=n*v
        return (dict(n=n_held,unavailable=n_missing,fallback=n_fallback),
                {k:[v/n_held for v in scores] for k,scores in sums.items()})


def summary(rows,paired):
    artists=defaultdict(dict)
    for k,p in rows.items():
        artists[GROUP[k][0]][k]=p
    base,alt=('context','title') if paired else ('meter','context')
    wins=losses_=0
    for works in artists.values():
        stats=average_work(works)
        wins+=stats[alt][0]<stats[base][0]
        losses_+=stats[alt][0]>stats[base][0]
    return dict(losses=average_work(rows),composers=len(artists),works=len(rows),wins=wins,losses_count=losses_)


def evaluate(task,version,paired=None,source=False):
    names=EXTERNAL if source else TRAIN
    rows={}
    support={}
    for artist in sorted({GROUP[k][0] for k in names}):
        sample=tuple(k for k in TRAIN if GROUP[k][0]!=artist)
        fit=Estimate(task,version,sample)
        for k in names:
            if GROUP[k][0]!=artist:
                continue
            support[k],result=fit.assess(k,paired)
            if result:
                rows[k]=result
    stats=summary(rows,paired)
    stats['observations']=sum(v['n'] for v in support.values())
    stats['missing']=sum(v['unavailable'] for v in support.values())
    stats['fallback']=sum(v['fallback'] for v in support.values())
    if paired:
        stats['titles']={g:summary({k:v for k,v in rows.items() if GROUP[k][2]==g},paired) for g in PAIR[paired]}
    if version=='all':
        stats['by_work']={k:dict(n=support[k]['n'],loss=v) for k,v in rows.items()}
        stats['unsupported']={k:v['unavailable'] for k,v in support.items() if v['unavailable']}
    return stats


def better(a,ref,new,both=True):
    if not a['losses']:
        return False
    x,y=a['losses'][ref],a['losses'][new]
    return y[0]<x[0] and (not both or y[1]<x[1])


def gates(results):
    kept={'context':{},'title':{}}
    for task in CUT:
        r=results[task]
        test=r['all']['held']
        passed=dict(held_both=better(test,'meter','context'),
                    majority=test['wins']>test['composers']/2,
                    unique=better(r['unique']['held'],'meter','context',False),
                    external=better(r['all']['external'],'meter','context',False))
        kept['context'][task]=dict(checks=passed,passed=all(passed.values()))
        kept['title'][task]={}
        for meter,genres in PAIR.items():
            by_name=r['all'][meter]['titles']
            unique=r['unique'][meter]['titles']
            checks=dict(support=all(by_name[g]['composers']>=2 for g in genres),
                        held_both=all(better(by_name[g],'context','title') for g in genres),
                        unique=all(better(unique[g],'context','title',False) for g in genres),
                        swapped=better(r['all'][meter],'swapped','title',False))
            kept['title'][task][meter]=dict(checks=checks,passed=all(checks.values()))
    return kept


def package(selection):
    data=dict(examples={},meters={})
    for name in CUT:
        fit=Estimate(name,'all',TRAIN)
        meters=sorted({sig for k in TRAIN for sig,_ in fit.targets[k]})
        for sig in meters:
            base=fit.estimate(sig)
            if base['composers']<2:
                continue
            levels=dict(base=base,context={},title={})
            prevs=sorted({p for k in TRAIN for m,p in fit.targets[k] if m==sig and p!='-'})
            for prev in prevs:
                conditioned=fit.estimate(sig,prev)
                if selection['context'][name]['passed'] and conditioned['composers']>=2:
                    levels['context'][prev]=conditioned
                if sig in PAIR and selection['title'][name][sig]['passed']:
                    by_title={g:fit.estimate(sig,prev,g) for g in PAIR[sig]}
                    if all(v and v['composers']>=2 for v in by_title.values()):
                        for genre,entry in by_title.items():
                            levels['title'].setdefault(genre,{})[prev]=entry
            data['meters'].setdefault(sig,{})[name]=levels
        for k in TRAIN:
            composer,work,genre,*_=GROUP[k]
            if genre not in 'CPS':
                continue
            key=composer+'-'+work
            for sig in sorted({m for m,p in fit.targets[k]}):
                total=columns([c for (m,p),c in fit.targets[k].items() if m==sig])
                if sum(total)<8:
                    continue
                entry=dict(p=norm(total),n=sum(total),works=1,composers=1)
                data['examples'].setdefault(key,{}).setdefault(sig,{})[name]=entry
    return data


def main():
    read()
    results={}
    for task in CUT:
        results[task]={}
        for version in ('all','unique'):
            result=dict(held=evaluate(task,version),external=evaluate(task,version,source=True))
            for meter in PAIR:
                result[meter]=evaluate(task,version,meter)
            results[task][version]=result
    selection=gates(results)
    weights=package(selection)
    (HERE/'dance25.json').write_text(json.dumps(weights,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n')
    info=dict(compressed=INFO['compressed_sha256'],training=TRAIN,external=EXTERNAL,
              metrics=results,gates=selection,stat_order=['nll','brier'])
    write(HERE/'results.json',info)
    for task in CUT:
        r=results[task]['all']
        print(task,r['held']['losses'],r['external']['losses'],selection['context'][task],
              [m for m,v in selection['title'][task].items() if v['passed']])
    print('peak MiB',usage())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    main()

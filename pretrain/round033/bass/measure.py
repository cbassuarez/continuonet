"""Whole-composer title contrasts on aggregate lower-pulse events, no model fitting."""
from collections import defaultdict
from math import log,log1p
from statistics import mean
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from survey import OUT,PRE,sources
from lower import ROLES
import review

PAIRS={'3/4':'CP','6/8':'SG','12/8':'SG'}
TASKS=('held','short','repeat','step')
SCENARIOS=('primary','unique','editor','same_role','uncertain','expanded','expanded_unique','external')


def average(work_scores,items):
    values=defaultdict(list)
    for k,v in work_scores.items():
        values[items[k]['composer']].append(v)
    return [mean(v)for v in values.values()]


def estimates(train,items):
    x=average(train,items)
    return (mean(x),(.5+sum(x))/(1+len(x))) if x else None


def compare(works,sig,task,case,links):
    # Additional sources stay out of the primary comparison.
    genre=PAIRS[sig]
    pool={}
    for k,v in works.items():
        if case in ('previous_keyboard','keyboard_unique')and k not in {'5368380','5377550','5601664','4820047','6283456'}:
            continue
        if case=='min10' and v['meters'].get(sig,{}).get('all',{}).get(task+'_n',0)<10:
            continue
        if v['title']not in genre or sig not in v['meters'] or v['role']=='conflict':
            continue
        if v['role']=='uncertain' and case!='uncertain':continue
        if v['group']=='external' and case!='external':continue
        if v['group']=='additional' and case not in ('expanded','expanded_unique','external'):continue
        row=v['meters'][sig]['unique' if 'unique'in case else 'all']
        n=row.get(task+'_n',0)
        if n:
            pool[k]=row[task]/n,n
    out={}
    for title in genre:
        other=next(t for t in genre if t!=title)
        observations={}
        for k,(x,n) in pool.items():
            w=works[k]
            if w['title']!=title or (w['group']=='external')!=(case=='external'):
                continue
            train={}
            for j,(y,m)in pool.items():
                a=works[j]
                if a['group']=='external' or w['composer']==a['composer']:
                    continue
                if case=='same_role' and w['role']!=a['role']:continue
                if case=='editor'and j in links.get(k,set()):continue
                train[j]=y
            stats={label:estimates({j:v for j,v in train.items()if works[j]['title']==label},works)
                   for label in genre}
            if not all(stats.values()):
                continue
            pos,p=stats[title]
            neg,q=stats[other]
            _,r=estimates(train,works)
            a,b=abs(pos-x),abs(neg-x)
            obs=dict(hits=n,actual=x,near=.5 if abs(a-b)<1e-12 else float(a<b))
            for name,z in (('pooled',r),('title',p),('swapped',q)):
                obs[name]=-(x*log(z)+(1-x)*log1p(-z))
                obs[name+'_brier']=x*(1-z)**2+(1-x)*z**2
            observations[k]=obs
        report=dict(composers=len({works[k]['composer']for k in observations}),
                    works=len(observations),n=sum(v['hits']for v in observations.values()))
        if observations:
            for field in next(iter(observations.values())):
                if field=='hits':continue
                report[field]=round(mean(average({k:v[field]for k,v in observations.items()},works)),6)
            if case in ('primary','expanded','external'):
                report['pieces']={k:[round(v[j],5)for j in ('actual','near','pooled','title','swapped')] for k,v in observations.items()}
        out[title]=report
    return out


def run():
    review.f.read()
    _,links=review.clusters()
    data=json.loads((OUT/'counts.json').read_bytes())
    assert not data['shared']
    works=data['works']
    assert set(ROLES)<=set(works)
    summary={}
    for sig in PAIRS:
        cases={}
        for case in SCENARIOS:
            if (sig=='3/4'and case in ('uncertain','expanded','expanded_unique','external'))or (sig=='12/8'and case=='uncertain'):
                continue
            cases[case]={t:compare(works,sig,t,case,links) for t in TASKS}
        summary[sig]=cases
    # Supplemental checks after seeing that the Lully chaconne contributes two bars.
    for case in ('previous_keyboard','keyboard_unique','min10'):
        summary['3/4'][case]={t:compare(works,'3/4',t,case,links) for t in TASKS}
    survey=json.loads((OUT/'survey.json').read_bytes())
    results=dict(archive=sources.PINS,survey=survey['counts'],summary=summary,**data)
    return results


if __name__=='__main__':
    assert __debug__
    print(json.dumps(run(),sort_keys=True,indent=1,ensure_ascii=False,allow_nan=False))

"""Evaluate fixed upper motion probabilities with whole-composer exclusion."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
from hashlib import sha256
from math import log,log1p
import itertools,json
D=Path(__file__).resolve().parent
DOC=json.loads((D/'counts.json').read_bytes())
WORK=DOC['works']
INFO={k:r['info'] for k,r in WORK.items()}
LABEL={k:i['label'] for k,i in INFO.items()}
OLD={'5368380','5377550','5601664','4820047','6283456'}
ADDED={'5637839','5078068'}
EXTERNAL={'160431'}
CP=sorted(OLD|ADDED)
SG=sorted(set(WORK)-set(CP)-EXTERNAL)
HEADS=('pooled','title','swapped')

def average(records):
    records=list(records)
    if not records:return None
    return {k:mean(r[k] for r in records) for k in records[0]}

def bank(ids,variant):
    cells={}
    for k in ids:
        tab=cells[k]={}
        for beat,old,new,extra,n,y,un,uy in WORK[k]['cells']:
            if variant=='single' and old+new:continue
            if variant=='barline' and beat!=1:continue
            tab[(beat,old,new,extra)]=(un,uy) if variant=='unique' else (n,y)
    return cells

def forecast(context,label,train,cells,labels):
    """Return prior, title estimate and swapped estimate only on common support."""
    data=defaultdict(lambda:defaultdict(list))
    for k in train:
        if context in cells[k]:
            n,y=cells[k][context]
            data[labels[k]][INFO[k]['composer']].append(y/n)
    if len(data)!=2:return None
    rates={name:mean(mean(v) for v in groups.values()) for name,groups in data.items()}
    pooled=(4*mean(rates.values())+.5)/5
    other,=set(rates)-{label}
    return pooled,(rates[label]+pooled)/2,(rates[other]+pooled)/2

def evaluate(ids,variant='full',labels=LABEL,external=None,hold='composer'):
    bank_ids=sorted(ids)
    test=sorted(external or ids)
    cells=bank(sorted(set(bank_ids)|set(test)),variant)
    details={}
    groups=defaultdict(lambda:defaultdict(list))
    for k in test:
        train=[j for j in bank_ids if k!=j and
              (hold=='work' or INFO[j]['composer']!=INFO[k]['composer']) and
              (variant!='role' or INFO[j]['role']==INFO[k]['role'])]
        n=y=0
        terms=defaultdict(float)
        for ctx,(m,z) in cells[k].items():
            estimates=forecast(ctx,labels[k],train,cells,labels)
            if estimates is None:continue
            n+=m
            y+=z
            for name,p in zip(HEADS,estimates,strict=True):
                terms[name+'_mean']+=p*m
                terms[name+'_loss']+=-z*log(p)-(m-z)*log1p(-p)
                terms[name+'_brier']+=z*(p-1)**2+(m-z)*p*p
        available=sum(n0 for n0,_ in cells[k].values())
        item=details[k]=dict(available=available,scored=n,near=y)
        if not n:continue
        means={key:v/n for key,v in terms.items()}|dict(observed=y/n)
        groups[labels[k]][INFO[k]['composer']].append(means)
        item.update(means)
    by_label={name:average(average(v) for v in composers.values()) for name,composers in groups.items()}
    balanced=average(by_label.values()) if len(by_label)==2 else None
    return dict(works=details,by_label=by_label,composers={name:len(v) for name,v in groups.items()},
                balanced=balanced,gain=balanced['pooled_loss']-balanced['title_loss'] if balanced else None)

def permutations():
    pair=[k for k in CP if INFO[k]['composer']=='lully']
    singles=sorted(set(CP)-set(pair))
    return [{'assigned_P':[a,b],'gain':evaluate(CP,labels={k:'P' if k in (a,b) else 'C' for k in CP})['gain']}
        for a,b in itertools.product(pair,singles)]

def compact(obj):
    if isinstance(obj,float):return round(obj,7)
    if isinstance(obj,list):return list(map(compact,obj))
    if isinstance(obj,dict):return {k:compact(v) for k,v in obj.items()}
    return obj

def main():
    for name,pin in DOC['pins'].items():assert sha256((D/name).read_bytes()).hexdigest()==pin
    out={'pins':{n:sha256((D/n).read_bytes()).hexdigest() for n in ('counts.json','score.py')}}
    out['CP']={v:evaluate(CP,v) for v in ('full','single','unique','role','barline')}
    out['SG']={v:evaluate(SG,v,hold='work') for v in ('full','single','unique','role','barline')}
    out['added_chaconnes']=evaluate(OLD,external=ADDED)
    out['arnold']=evaluate(SG,external=EXTERNAL)
    out['swaps']=permutations()
    gain=out['CP']['full']['gain']
    out['as_large']=sum(z['gain']>=gain-1e-12 for z in out['swaps'])
    (D/'results.json').write_text(json.dumps(compact(out),sort_keys=True,indent=1)+'\n')
    for group in ('CP','SG'):
        for variant,test in out[group].items():
            print(group,variant,test['composers'],round(test['gain'] or 0,5),[(k,v['scored']) for k,v in test['works'].items()])
if __name__=='__main__':main()

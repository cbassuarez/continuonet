"""Pretrain on upper voices and adapt subdivision choices to written bass returns."""
from collections import Counter,defaultdict
from dataclasses import dataclass,replace
from fractions import Fraction as F
from hashlib import sha256
import json
from math import gcd,log
from pathlib import Path
from random import Random
from statistics import mean
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pedal_data import ROOT,ARCHIVES,TRAIN_PREFIX,HELD_PREFIX,_read
from cell_timing import context

WIDTHS=(1440,1920,2880,3840)
LABELS=('1:1:1','1:1:2','1:2:1','2:1:1','3:1:2','2:3:1','1:1:4','4:1:1','6:1:1','other')
KINDS=('width','meter','phase','return')
UNIFORM={k:1/len(LABELS) for k in LABELS}
ARCHIVE=ROOT/'local/work/v20/corpus20/concerts.zip'


@dataclass(frozen=True)
class Triple:
    group:str
    title:str
    bass:bool
    width:int
    meter:str
    phase:str
    back:bool
    third:bool
    label:str

    def keys(self):
        a=str(self.width)
        b=a+'|'+self.meter
        c=b+'|'+self.phase
        return (a,b,c,c+('|back' if self.back else '|other'))


def read(held):
    assert sha256(ARCHIVE.read_bytes()).hexdigest()==ARCHIVES['concerts']
    with ZipFile(ARCHIVE) as z:
        for member in sorted(z.namelist()):
            title=member.split('/')[-1].split('.')[0]
            if not member.endswith('.notes.tsv') or not title.startswith(HELD_PREFIX if held else TRAIN_PREFIX):continue
            group=title[:3] if title.startswith('c') else 'parnasse'
            rows=_read(z,title,'notes')
            bottom=max(int(r['staff']) for r in rows)
            voices=defaultdict(list)
            for r in rows:
                voices[r['staff'],r['mc'],r['voice']].append(r)
            for (staff,_,_),voice in voices.items():
                events=defaultdict(list)
                for r in voice:events[F(r['mn_onset'])*3840].append(r)
                line=[]
                busy=0
                ordered=sorted(events)
                for i,t in enumerate(ordered):
                    notes=events[t]
                    n=notes[0]
                    end=t+max(F(x['duration'])*3840 for x in notes)
                    if (len(notes)!=1 or n.get('gracenote') or n.get('tied') or t<busy
                        or (i+1<len(ordered) and end>ordered[i+1])
                        or end<=t or t.denominator!=1 or end.denominator!=1 or
                        t<0 or end>F(n['timesig'])*3840):
                        line=[]
                    else:
                        if line and line[-1][1]!=t:line=[]
                        line.append((int(t),int(end),int(n['midi'])))
                    busy=max(end,busy)
                    if len(line)<3:continue
                    a,b,c=line[-3:]
                    if a[2]==b[2] or b[2]==c[2]:continue
                    width=c[1]-a[0]
                    if width not in WIDTHS:continue
                    ds=[y-x for x,y,m in (a,b,c)]
                    raw=':'.join(str(d//gcd(*ds)) for d in ds)
                    phase=context(n['timesig'],a[0],width,[a[2],b[2],c[2]])[3]
                    yield Triple(group,title,int(staff)==bottom,width,n['timesig'],phase,
                                 a[2]==c[2],abs(a[2]-b[2]) in (3,4),raw if raw in LABELS else 'other')


def fit(rows,prior=None):
    cells=defaultdict(lambda:defaultdict(Counter))
    for x in rows:
        for key in x.keys():cells[key][x.group,x.title][x.label]+=1
    out={}
    for key,titles in sorted(cells.items(),key=lambda kv:(kv[0].count('|'),kv[0])):
        parent=key.rpartition('|')[0]
        totals=sum(titles.values(),Counter())
        coverage=[totals.total(),len(titles),len({group for group,_ in titles})]
        if parent and (parent not in out or any(x<v for x,v in zip(coverage,(12,3,2)))):continue
        prev=out[parent]['p'] if parent else UNIFORM
        if prior:
            base=prior[key]['p'] if key in prior else prev
            prev={y:(prev[y]+base[y])/2 for y in LABELS} if parent else base
        p={y:(3*prev[y]+sum(t[y]/t.total() for t in titles.values()))/(3+len(titles)) for y in LABELS}
        assert min(p.values())>0 and abs(sum(p.values())-1)<1.e-8
        out[key]=dict(p=p,counts=dict(sorted(totals.items())),support=coverage)
    return out


def shuffled(rows):
    cells=defaultdict(list)
    for x in rows:cells[x.title,x.bass,x.width,x.meter].append(x.phase)
    rng=Random(42017)
    for v in cells.values():rng.shuffle(v)
    return [replace(x,phase=cells[x.title,x.bass,x.width,x.meter].pop()) for x in rows]


def models(rows):
    base=[x for x in rows if x.bass]
    upper=fit(x for x in rows if not x.bass)
    mixed=fit(base,upper)
    scrambled=shuffled(rows)
    shuffled_fit=fit((x for x in scrambled if x.bass),fit(x for x in scrambled if not x.bass))
    return {'lower':fit(base),'adapted':mixed,'upper':upper,
            'shuffled':shuffled_fit,'lowerShuffle':fit(shuffled(base))}


def losses(data,training,cv):
    groups={}
    for g in sorted({x.group for x in data}):
        table=models([x for x in training if not cv or x.group!=g])
        targets=[x for x in data if x.group==g and x.bass and x.back]
        group=groups[g]={}
        for test,pred in [('returns',lambda x:True),('longer',lambda x:x.width>1440),
                          ('thirds',lambda x:x.third)]:
            loss=defaultdict(lambda:defaultdict(list))
            support=Counter()
            subset=[x for x in targets if pred(x)]
            for x in subset:
                for method,by_key in table.items():
                    p=UNIFORM
                    for k,key in zip(KINDS,x.keys(),strict=True):
                        if key in by_key:
                            p=by_key[key]['p']
                            support[method+'-'+k]+=1
                        loss[method+'-'+k][x.title].append(-log(p[x.label]))
            group[test]=dict(n=len(subset),support=dict(support),
                titles=len({x.title for x in subset}),
                scores={k:mean(mean(v) for v in d.values()) for k,d in loss.items()})
    return groups


def average(groups,test):
    cols=defaultdict(list)
    for group in groups.values():
        for k,v in group[test]['scores'].items():cols[k].append(v)
    return {k:mean(v) for k,v in cols.items()}


def summary(rows):
    return {k:dict(Counter(f'{x.width}|{x.label}' for x in rows if pred(x)))
        for k,pred in [('upper',lambda x:not x.bass),('bass',lambda x:x.bass),
                       ('returns',lambda x:x.bass and x.back),('thirds',lambda x:x.bass and x.back and x.third)]}


def main():
    training=list(read(False))
    cv=losses(training,training,True)
    scores=average(cv,'returns')
    names=[method+'-'+depth for depth in KINDS for method in ['lower','adapted']]
    best=min(scores[k] for k in names)
    chosen=next(k for k in names if scores[k]<=best+.005)
    model,depth=chosen.split('-')
    print('Selected',chosen,flush=True)
    held=list(read(True))
    ev=losses(held,training,False)
    ref=model+'-width'
    control=('shuffled' if model=='adapted' else 'lowerShuffle')+'-'+depth
    details={}
    for target in ('returns','longer','thirds'):
        groups=[x[target]['scores'] for x in ev.values() if x[target]['n']]
        avg=average(ev,target)
        if not groups:continue
        wins=sum(x[chosen]<x[ref] for x in groups)
        details[target]=dict(held=avg,validation=average(cv,target),
                wins=wins,groups=len(groups),passes=avg[chosen]<avg[ref] and 2*wins>len(groups)
                and (depth=='meter' or avg[chosen]<avg[control]))
        print(target,[(k,round(avg[k],5)) for k in (chosen,ref,control)],wins,len(groups))
    deploy=all(details[t]['passes'] for t in ('returns','longer'))
    table=models(training)[model]
    report=dict(archive=ARCHIVES['concerts'],selection=chosen,accepted=deploy,reference=ref,
          control=control,training=summary(training),diagnostics=summary(held),cv=cv,held=ev,results=details)
    (HERE/'bow_rhythm_fit.json').write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')
    print('Accepted',deploy,'contexts',len(table),'bass support',sum(report['training']['returns'].values()))
    if deploy:
        data={k:v for k,v in table.items() if k.count('|')<=KINDS.index(depth)}
        (HERE/'bow_rhythm.json').write_text(json.dumps(dict(choice=chosen,table=data),sort_keys=True)+'\n')


if __name__=='__main__':main()

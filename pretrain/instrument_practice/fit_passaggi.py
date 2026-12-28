"""Predict the next directed interval. No audio, phrases or pitches exported."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import groupby
import json
from math import log
from pathlib import Path
from random import Random
from statistics import mean
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pedal_data as co, pedal_extra as sc

STEPS=(-4,-3,-2,-1,1,2,3,4)
SEED=71111


def step(x,y):
    size=abs(y-x)
    return ((1 if y>x else -1)*((size+1)//2)) if 1<=size<=7 else 0


def rows(which):
    if which=='sonatas':
        path,names,spans=sc.ARCHIVE,sc._train(),list(sc.extra())
        assert sha256(path.read_bytes()).hexdigest()==sc.ARCHIVE_HASH
    else:
        held=which=='diagnostic'
        paths=co.HELD_PREFIX if held else tuple(f'c{i:02}n' for i in range(5,11))
        path=co.ROOT/'local/work/v20/corpus20/concerts.zip'
        assert sha256(path.read_bytes()).hexdigest()==co.ARCHIVES['concerts']
        spans=list(co.couperin(held))
        with ZipFile(path) as z:
            names=[s.split('/')[-1].split('.')[0] for s in sorted(z.namelist())
                   if s.endswith('.notes.tsv') and s.split('/')[-1].startswith(paths)]
    with ZipFile(path) as z:
        for title in names:
            bars=co._clock(co._read(z,title,'measures'))
            lines=defaultdict(list)
            pedals=[(a,b) for name,_,a,b,*_ in spans if name==title]
            for n in co._read(z,title,'notes'):
                if n['staff']!='1' or n.get('gracenote'):continue
                seg,base,end,_=bars[int(n['mc'])]
                a=base+4*F(n['mc_onset'])
                b=a+4*F(n['duration'])
                assert a<b<=end
                lines[seg,n['voice']].append((a,b,int(n['midi']),bool(n.get('tied'))))
            for notes in lines.values():
                history=[]
                prev=None
                for a,at in groupby(sorted(notes),lambda v:v[0]):
                    group=list(at)
                    _,b,m,tied=group[0]
                    if len(group)!=1 or tied or b-a>1:
                        prev=None
                        history=[]
                        continue
                    delta=step(prev[2],m) if prev and prev[1]==a else 0
                    if delta:
                        if len(history)==2:
                            pedal=any(t<=history[0][0] and b<=u for t,u in pedals)
                            yield (title,tuple(v for _,v in history),delta,pedal)
                        history=(history+[(prev[0],delta)])[-2:]
                    else:history=[]
                    prev=(a,b,m)


def train(data,mix=False):
    dest=[r[2] for r in data]
    if mix:Random(SEED).shuffle(dest)
    counts=defaultdict(Counter)
    for (_,h,_,stable),y in zip(data,dest,strict=True):
        for prefix in ((),h[-1:],h):
            counts[prefix][y]+=1
            if stable:counts['pedal',prefix][y]+=1
    return counts


def estimate(table,h,d,adapt=False):
    p={x:1/len(STEPS) for x in STEPS}
    for h0 in [(),h[-1:],h][:d+1]:
        c=table.get(h0,Counter())
        n=1 if not h0 else 16
        p={x:(c[x]+n*q)/(n+c.total()) for x,q in p.items()}
    if adapt:
        c=table.get(('pedal',h0),Counter())
        p={x:(c[x]+12*q)/(12+c.total()) for x,q in p.items()}
    return p


def test(table,mixed,held,stable):
    out={}
    for name,src,d,adapt in [('histogram',table,0,False),('one',table,1,False),('two',table,2,False),
                             ('shuffle',mixed,2,False),('one_pedal',table,1,True),('two_pedal',table,2,True)]:
        by=defaultdict(list)
        for title,h,y,over in held:
            if stable and not over:continue
            by[title].append(-log(estimate(src,h,d,adapt)[y]))
        out[name]=round(mean(map(mean,by.values())),6) if by else None
    return out


def main():
    folds={k:list(rows(k)) for k in ('concerts','sonatas','diagnostic')}
    names={k:{r[0]for r in data} for k,data in folds.items()}
    assert sum(map(len,names.values()))==len(set.union(*names.values()))
    report={'seed':SEED,'data':{k:dict(names=sorted(names[k]),count=len(data),
               stable=sum(int(r[-1])for r in data),targets=sorted(Counter(r[2] for r in data).items()))
               for k,data in folds.items()}}
    result={}
    for train_set,held in [('concerts','sonatas'),('sonatas','concerts'),('pooled','diagnostic')]:
        train_rows=folds['concerts']+folds['sonatas'] if train_set=='pooled' else folds[train_set]
        table=train(train_rows)
        mixed=train(train_rows,True)
        assert table[()]==mixed[()]
        result[held]={label:test(table,mixed,folds[held],stable)
                      for label,stable in [('all',False),('pedal',True)]}
        print(held,len(folds[held]),report['data'][held]['stable'],result[held],flush=True)
    cv=[result[k]['all'] for k in ('concerts','sonatas')]
    def eligible(key):
        return all(t[key]<min(t['histogram'],t['shuffle']) for t in cv)
    d=1 if eligible('one') else 0
    if eligible('two') and (not d or sum(t['two']-t['one']for t in cv)<0):d=2
    tag=['histogram','one','two'][d]
    adapt=d>0 and all(r['pedal'][tag]!=None and r['pedal'][tag+'_pedal']<r['pedal'][tag] for r in result.values())
    weights={}
    for h in table:
        if len(h)>d or (h and h[0]=='pedal'):continue
        key=','.join(map(str,h))
        weights[key]=[round(p,8) for p in estimate(table,h,len(h)).values()]
        if adapt:weights['P'+key]=[round(p,8) for p in estimate(table,h,len(h),True).values()]
    assert sum(weights[''])>.999 and all(abs(sum(v)-1)<1.e-6 for v in weights.values())
    raw=json.dumps(dict(depth=d,adapt=adapt,weights=weights),sort_keys=True,separators=(',',':'))+'\n'
    (HERE/'passaggio_model.json').write_text(raw)
    report.update(scores=result,depth=d,adapt=adapt,fit=sha256(raw.encode()).hexdigest(),
                  sources=[co.ARCHIVES['concerts'],sc.ARCHIVE_HASH,sc.SPLIT_HASH])
    (HERE/'passaggio_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('depth',d,'adapt?',adapt,report['fit'])


if __name__=='__main__':main()

"""When upper notes enter above a sounding bass. See INSIDE.md before fitting."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pedal_data as library
from inside_phase import NAMES, design, score

SEED=71111


@dataclass(frozen=True)
class Window:
    title:str
    group:str
    meter:str
    start:int
    length:int
    entries:tuple
    returns:tuple

    def matrix(self, shift=0):
        return np.asarray([design(self.length,self.start+shift,self.meter,j)
                           for j in range(1,self.length)],dtype=float)


def extract(kind,diagnostic=False):
    path=library.ROOT/f'local/work/v20/corpus20/{kind}.zip'
    assert sha256(path.read_bytes()).hexdigest()==library.ARCHIVES[kind]
    starts=library.HELD_PREFIX if diagnostic else library.TRAIN_PREFIX
    stats=Counter()
    windows=[]
    with ZipFile(path) as z:
        for f in sorted(z.namelist()):
            title=f.split('/')[-1].split('.')[0]
            if not f.endswith('.notes.tsv') or not title.startswith(starts):
                continue
            group=title[:3] if title.startswith('c') else title.split('_')[0]
            rows=[r for r in library._read(z,title,'notes') if not r.get('gracenote')]
            bottom=max(int(r['staff']) for r in rows)
            bars=defaultdict(list)
            for r in rows:
                a=Fraction(r['mn_onset'])*16
                b=a+Fraction(r['duration'])*16
                bars[r['mc']].append((a,b,int(r['midi']),int(r['staff'])==bottom,
                                      r['tied'] not in ('0','-1'),r['timesig']))
            for events in bars.values():
                for t,u,m,lower,new,sig in events:
                    if not lower or not new or not 4<=u-t<=32:
                        continue
                    stats['proposed']+=1
                    if t<0 or u>Fraction(sig)*16 or t.denominator!=1 or u.denominator!=1:
                        stats['edge']+=1
                        continue
                    if any(a<u and b>t and (k<m or k==m and t<a and onset)
                           for a,b,k,_,onset,_ in events):
                        stats['undercutOrRepeated']+=1
                        continue
                    if sum(a==t and k==m for a,b,k,*_ in events)>1:
                        stats['doubledBass']+=1
                        continue
                    grip={k for a,b,k,*_ in events if a<=t<b and k>m}
                    if not grip:
                        stats['bare']+=1
                        continue
                    upper=[(a-t,k) for a,b,k,_,onset,_ in events if t<a<u and onset and k>m]
                    if any(i.denominator!=1 for i,k in upper):
                        stats['offGrid']+=1
                        continue
                    attacks=tuple(sorted({int(i) for i,k in upper}))
                    renewals=tuple(sorted({int(i) for i,k in upper if k in grip}))
                    windows.append(Window(title,group,sig,int(t),int(u-t),attacks,renewals))
    assert stats['proposed']==sum(v for k,v in stats.items() if k!='proposed')+len(windows)
    stats.update(hosts=len(windows),titles=len({x.title for x in windows}),
                 occupied=sum(bool(x.entries) for x in windows),
                 withReturn=sum(bool(x.returns) for x in windows),
                 positive=sum(len(x.entries) for x in windows),positions=sum(x.length-1 for x in windows))
    return windows,dict(stats)


def fit(windows,n,prior=None,shuffle=False):
    rng=Random(SEED)
    count=Counter(w.title for w in windows)
    xs=[]; ys=[]; mass=[]
    for w in windows:
        shift=rng.randrange(int(Fraction(w.meter)*16)) if shuffle else 0
        xs.append(w.matrix(shift)[:,:n])
        ys.extend(i in w.entries for i in range(1,w.length))
        mass.extend([1/(count[w.title]*(w.length-1))]*(w.length-1))
    x=np.vstack(xs)
    y=np.asarray(ys,dtype=float)
    m=np.array(mass)/sum(mass)
    target=np.zeros(n) if prior is None else prior[:n]
    weights=target.copy()
    ridge=np.array([1.e-7]+[.01]*(n-1))
    def objective(w):
        z=x@w
        return m@(np.logaddexp(0,z)-y*z)+.5*ridge@((w-target)**2)
    for _ in range(24):
        p=np.exp(-np.logaddexp(0,-x@weights))
        h=(x.T*(m*p*(1-p)))@x+np.diag(ridge)
        grad=x.T@(m*(p-y))+ridge*(weights-target)
        step=np.linalg.solve(h,grad)
        current=objective(weights)
        while objective(weights-step)>current+1.e-14:
            step*=.5
        weights-=step
    assert np.max(np.abs(grad))<1.e-7
    assert np.isfinite(weights).all()
    return np.pad(weights,(0,len(NAMES)-n))


def train(pre,adapt):
    models={}
    for name,n,shuffle in [('constant',1,False),('middle',2,False),('relative',6,False),
                           ('phase',len(NAMES),False),('shuffle',len(NAMES),True)]:
        init=fit(pre,n,shuffle=shuffle)
        models[name]=fit(adapt,n,init,shuffle)
        if name=='phase':
            models['scratch']=fit(adapt,n)
            models['pretrain']=init
    return models


def evaluate(rows,models):
    bins=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for w in rows:
        x=w.matrix()
        y=np.array([int(i in w.entries) for i in range(1,w.length)])
        for label,weights in models.items():
            z=x@weights
            assert abs(z[0]-score(weights,w.length,w.start,w.meter,1))<1.e-8
            binary=float(np.mean(np.logaddexp(0,z)-y*z))
            bins['binary'][w.title][label].append(binary)
            # Conditional on an observed attack, normalize marginal probability
            # over occupied and empty positions in this particular written span.
            p=1/(1+np.exp(-z))
            loss=-np.log(p/p.sum())
            for name,indices in [('onset',w.entries), ('return',w.returns),
                                 ('long',w.entries if w.length>=12 else ()),
                                 ('longReturn',w.returns if w.length>=12 else ())]:
                if indices:
                    bins[name][w.title][label].append(float(loss[np.array(indices)-1].mean()))
    return {task:dict(n=sum(len(d['phase']) for d in titles.values()),titles=len(titles),
            loss={k:mean(mean(d[k]) for d in titles.values()) for k in models})
            for task,titles in bins.items()}


def export_weights(windows, weights):
    # A global duration maximum alone would admit e.g. an entire 6/8 bar
    # even though that combination never appears in the adaptation split.
    support=defaultdict(Counter)
    for w in windows:
        support[w.meter, w.start, w.length].update(
            hosts=1, occupied=int(bool(w.entries)), returns=int(bool(w.returns)))
    return dict(names=NAMES, weights=list(weights),
                windows=[dict(meter=m,start=a,length=d,**counts)
                         for (m,a,d),counts in sorted(support.items())])


def main():
    pre,pinv=extract('clavecin')
    trainset,tinv=extract('concerts')
    print(pinv,tinv,flush=True)
    models=train(pre,trainset)
    check,cinv=extract('concerts',True)
    assert not ({r.title for r in pre+trainset}&{r.title for r in check})
    groups=sorted({r.group for r in check})
    assert groups==['c11','c12','c13','c14','parnasse']
    details={g:evaluate([w for w in check if w.group==g],models) for g in groups}
    summary={}
    for target in ['binary','onset','return','long','longReturn']:
        data=[d[target] for d in details.values() if target in d]
        if not data:continue
        loss={k:mean(r['loss'][k] for r in data) for k in models}
        summary[target]=dict(groups=len(data),n=sum(d['n'] for d in data),loss=loss,
            wins=sum(r['loss']['phase']<r['loss']['relative'] for r in data))
        print(target,summary[target])
    def wins(name,other):
        return name in summary and summary[name]['loss']['phase']<summary[name]['loss'][other]
    passed=(wins('onset','relative') and wins('onset','shuffle') and summary['onset']['wins']>=4
            and wins('return','relative') and wins('long','relative'))
    out=dict(training=[pinv,tinv],diagnostic=cinv,details=details,summary=summary,
             decision=passed,features=NAMES,models={k:v.tolist() for k,v in models.items()},
             sources=library.ARCHIVES,seed=SEED,design=sha256((HERE/'inside_phase.py').read_bytes()).hexdigest())
    (HERE/'inside_fit.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
    if passed:
        result=export_weights(trainset,models['phase'].tolist())
        (HERE/'inside_weights.json').write_text(json.dumps(result,indent=1)+'\n')
    print('Accepted',passed)


if __name__=='__main__':main()

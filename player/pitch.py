"""Learn the probability of the NEXT feasible three-key grip.

Training and dev selection: python3 pitch.py fit
Single held-out score:      python3 pitch.py test

Only performed pitches are labels. The candidate set is a constraint. ACoRD
001–003 supply all weights and counts. Entire work 004 selects shrinkage and
history depth. Test 005 is opened for scoring only by the test command.
"""
import sys, json, math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np
import align, corpus, voices
from figures import keyinfo
from train import Prior

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT/'results/pitch.json'
REPORT = ROOT/'results/pitch-metrics.json'

def compact(s):
    return (int(s.b),str(s.role),bool(s.beat==0),float(s.d))

@lru_cache(65536)
def attributes(a,b,u,v):
    """Three nested exponential-family policies. No imposed feature signs."""
    bass,role,strong,duration=b
    step=bass-a[0]
    t=v[-1];low=v[0];span=t-low
    treble=(t-bass)%12
    center=(t-72)/6
    simple=(center,center**2,(low-60)/6,((low-60)/6)**2,
            (low-bass)/12,((low-bass)/12)**2,span==12,
            (v[1]-low)/6,(t-v[1])/6,
            low%12==bass%12, v[1]%12==bass%12,treble==0,
            strong*center, min(duration,2)*center,
            center*(bass-48)/7,center*step/7)
    shape=tuple(int(treble==i) for i in range(12))
    simple+=shape+tuple(int(role=='6')*v for v in shape)
    dy=t-u[-1]
    top=(dy/5,abs(dy)/5,dy*dy/100,dy==0,abs(dy)==1,abs(dy)==2,
         abs(dy)>5,step*dy>0,step*dy<0,step==0 and dy==0,
         (step+dy)==0, (dy-step)%12==0 and step*dy>0,
         (dy==0)*strong,(dy==0)*min(duration,2), abs(dy)*abs(step)/50)
    inner=()
    for j in (0,1):
        dz=v[j]-u[j]
        inner+=(dz/5,abs(dz)/5,dz*dz/100,dz==0,abs(dz)==1,abs(dz)==2,
                abs(dz)>5,step*dz>0,step*dz<0,dy*dz>0,
                dz==dy,abs(dy-dz)/5,dz==0 and step==0,
                (dz-step)%12==0 and dz*step>0)
    inner+=(len(set(v)&set(u)),sum(x==y for x,y in zip(u,v)),v==u,
            abs(span-u[-1]+u[0])/5,span==u[-1]-u[0],v[1]-u[1]==v[0]-u[0],
            v[0]>u[1] or u[0]>v[1],v[1]>u[2] or u[1]>v[2])
    return simple,top,inner

def features(a,b,u,v,depth):
    return sum(attributes(a,b,u,v)[:depth],())

def choices(b,pcs,must,role,home):
    allow=None
    if role=='_' and b%12 in ((home+3)%12,(home+4)%12,(home-1)%12):
        allow=(b+8+(b%12==(home+3)%12))%12
    if role=='7' and (b+7)%12 in pcs and (b+7)%12 not in must:
        allow=b%12
    try:
        return tuple(g for g,_ in voices.layouts(b,tuple(pcs),tuple(must),role,allow))
    except ValueError:
        return ()

def extract(work_ids):
    """Read original key-down and key-up pairs. Anchors only come from alignment."""
    from zipfile import ZipFile
    with ZipFile(ROOT/'acord.zip') as z:
        performances={}
        for f in z.namelist():
            if not f.startswith('ACoRD') or not f.endswith('.mid') or '/Performances/' not in f:continue
            player,piece,_,take=Path(f).stem.split('_')
            if int(piece) in work_ids:
                performances[int(piece),player,int(take)]=align.load_midi(z.read(f))
    scores=corpus.get_scores()
    priors=defaultdict(Counter)
    rows=[];sizes=defaultdict(Counter)
    for take in json.loads((ROOT/'aligned.json').read_text()):
        k=take['piece']
        if k not in work_ids:continue
        tag=k,take['player'],take['take']
        seq=scores[k];gs=take['groups']
        assert [e['id'] for e in seq]==[g['id'] for g in gs]
        home=keyinfo(corpus.KEY[k])[1]
        anchors={(e['b'],g['t']) for e,g in zip(seq,gs) if g['t'] is not None}
        keys=[(p,t,t+d) for p,t,d in performances[tag] if (p,t) not in anchors and d>=.018]
        sizes[k]['takes']+=1
        prev=old=None
        for i,e in enumerate(seq):
            on=gs[i]['t'];off=gs[i+1]['t'] if i+1<len(gs) else None
            if on is None or off is None or not .115<off-on<5 or e['do'] is None:
                prev=old=None
                sizes[k]['skipped_bass_intervals']+=1
                continue
            for j,p in enumerate(e['parts']):
                # Single fixed slice. Never choose the location for best agreement.
                time=on+(off-on)*(p['off']+.35*p['d'])/e['d']
                b=e['b']
                grip=tuple(sorted({m for m,t,u in keys if m>b and t<=time<u}))
                role=p['fam'] if p['explicit'] or p['fam']!='53' else '_'
                obs=(b,role,bool(e['accent'] and j==0),float(p['d']))
                support=choices(b,p['tones'],p['required'],role,home)
                sizes[k]['sampled_slots']+=1
                if grip:
                    priors['top'+role][(grip[-1]-b)%12]+=1
                    if old:
                        delta=b-old[0]
                        priors['line'+str(delta)][grip[-1]-old[1]]+=1
                        priors['line*'][grip[-1]-old[1]]+=1
                        priors[f'bass{old[2]},{role}'][delta]+=1
                        priors['bass*'][delta]+=1
                    old=(b,grip[-1],role)
                else:old=None
                if grip not in support:
                    prev=None
                    continue
                sizes[k]['exact_supported_grips']+=1
                if prev is not None and len(support)>1:
                    a,u=prev
                    rows.append((a,obs,u,support,grip,tag))
                    sizes[k]['decisions']+=1
                prev=(obs,grip)
    return rows,dict(priors),dict(sizes)

def pack(rows,depth):
    # Collapse repeated score/previous-grip states for learning only.
    grouped=defaultdict(Counter)
    for a,b,u,vs,g,_ in rows:
        grouped[a,b,u,vs][g]+=1
    design=[];start=[];y=[]
    for (a,b,u,vs),counts in grouped.items():
        start.append(len(y))
        for v in vs:
            design.append(features(a,b,u,v,depth))
            y.append(counts[v])
    x=np.array(design,float);y=np.array(y,float)
    idx=np.array(start)
    nd=np.diff(np.r_[idx,len(y)])
    grp=np.repeat(np.arange(len(idx)),nd)
    mass=np.add.reduceat(y,idx)[grp]
    return x,y,idx,grp,mass

def fit(train,depth,lam):
    x,y,idx,grp,mass=pack(train,depth)
    def objective(w):
        log=x@w
        log-=np.maximum.reduceat(log,idx)[grp]
        exp=np.exp(log)
        norm=np.add.reduceat(exp,idx)[grp]
        f=float(y@(np.log(norm)-log)+lam/2*(w@w))
        return f, x.T@(mass*exp/norm-y)+lam*w
    # Deterministic full-batch BFGS with Armijo backtracking.
    n=x.shape[1];w=np.zeros(n);H=np.eye(n)/len(train)
    f,g=objective(w)
    for iteration in range(300):
        if abs(g).max()<1.e-6:break
        delta=-H@g
        for _ in range(40):
            f1,g1=objective(w+delta)
            if f1<=f+1.e-4*(delta@g):break
            delta*=.5
        if f-f1<1e-10:break
        diff=g1-g
        eta=diff@delta
        if eta>1.e-13:
            r=H@diff
            H+=((1+(r@diff)/eta)*np.outer(delta,delta)-np.outer(r,delta)-np.outer(delta,r))/eta
        w+=delta;g=g1;f=f1
    return w.tolist()

class Grips(Prior):
    def __init__(self,data):
        super().__init__(data)
        self.depth=int(data['depth'])
        self.coef=np.array(data['coef'],float)
    @lru_cache(32768)
    def distribution(self,a,b,u,vs):
        # lognormalizer depends on the previous grip; omitting it distorts paths.
        X=np.asarray([features(a,b,u,v,self.depth) for v in vs],float)
        z=X@self.coef
        z-=z.max()
        return dict(zip(vs,(math.log(np.exp(z).sum())-z).tolist()))
    def costs(self,a,b,u,vs):
        """Preferred when the caller already has the admissible next grips."""
        return self.distribution(compact(a),compact(b),tuple(u),tuple(map(tuple,vs)))
    def cost(self,a,b,u,v):
        """Negative log probability in nats conditional on previous grip."""
        vs=choices(b.b,b.pcs,b.must,b.role,(7*b.sig)%12)
        if tuple(v) not in vs:vs=vs+(tuple(v),)
        return self.costs(a,b,u,vs)[tuple(v)]

@lru_cache(1)
def load():
    return Grips(json.loads(WEIGHTS.read_text()))

def score(model,rows):
    scores=[];people=defaultdict(list)
    for a,b,u,vs,g,tag in rows:
        nll=model.distribution(a,b,u,vs)
        pred=min(nll,key=nll.get)
        top=sum(math.exp(-z) for v,z in nll.items() if v[-1]==g[-1])
        scores.append((nll[g],pred==g,-math.log(top),pred[-1]==g[-1],abs(pred[-1]-g[-1])))
        people[tag[1]].append(nll[g])
    stats=dict(zip(('grip_nll','grip_exact','treble_nll','winning_grip_top_exact','top_mae_semitones'),np.mean(scores,axis=0).tolist()))
    stats['grip_nll_by_player']={p:round(float(np.mean(s)),6) for p,s in people.items()}
    return stats

NOTES=[
 'Training 001,002,003. Entire work 004 selects L2 by natural-log loss independently for each feature family. Final winner is lowest 004 loss. 005 used only for test. The same seven performers can occur in all splits.',
 'Original ACoRD MIDI at 35 percent of each score figure span linearly interpolated between adjacent aligned bass attacks. Remove all exact bass anchors, attacks below or equal to current bass, and notes shorter than 18 ms. No passage crosses a rest, take boundary, rejected span or unsupported grip.',
 'A decision requires two consecutive observed three-key grips in the constrained layout set and at least two next options. Exact membership is restrictive. An observed grip labels sounding pitches, not literal finger identity. Whole-trajectory improvisation quality is outside this conditional experiment.',
 'Every candidate shares the same score and previous grip. Score-only uses current height, span, intervals, bass step, beat and duration. Top adds previous sounding highest note. All adds the two lower sorted notes and common tones. Only the support constrains signs. No previous harmony weights or figures-specific rewards enter the optimizer.',
 'Next-grip log loss in nats, lower is better. Uniform log loss equals mean log number of admissible next grips. Prediction is conditional on the actual previous grip, no model-generated history in this report.'
]
NAMES=('score_only','top_motion','all_motion')
def stats(rows):
    return dict(choices=float(np.mean([len(r[3]) for r in rows])),uniform_nll=float(np.mean([math.log(len(r[3])) for r in rows])))
def train():
    tr,counts,n=extract({1,2,3})
    dev,_,dn=extract({4})
    candidates=[];search={}
    for j,name in enumerate(NAMES,1):
        opts=[]
        for lam in (.1,1.,10.,100.):
            model=Grips(dict(counts=counts,depth=j,coef=fit(tr,j,lam),l2=lam))
            m=score(model,dev)
            opts.append((m['grip_nll'],model.data,m))
        search[name]={v['l2']:loss for loss,v,_ in opts}
        candidates.append(min(opts,key=lambda z:z[0]))
    _,best,_=min(candidates,key=lambda z:z[0])
    data=dict(**best,alternatives=[{k:v for k,v in m.items() if k!='counts'} for _,m,_ in candidates])
    WEIGHTS.write_text(json.dumps(data,indent=1)+'\n')
    report=dict(notes=NOTES,train=n,dev=dn,dev_support=stats(dev),validation_grid=search,
                validation={name:z[-1] for name,z in zip(NAMES,candidates)},
                winner=NAMES[best['depth']-1],l2=best['l2'])
    REPORT.write_text(json.dumps(report,indent=2)+'\n')
    print(n,dn,search,report['winner'],report['l2'])
def test():
    report=json.loads(REPORT.read_text())
    data=json.loads(WEIGHTS.read_text())
    rows,_,n=extract({5})
    scores={name:score(Grips(dict(counts=data['counts'],**v)),rows) for name,v in zip(NAMES,data['alternatives'])}
    report.update(test=n,test_support=stats(rows),held_out=scores)
    REPORT.write_text(json.dumps(report,indent=2)+'\n')
    print(n,stats(rows),scores)
if __name__=='__main__':
    if sys.argv[1:]==['fit']:train()
    elif sys.argv[1:]==['test']:test()
    else:raise SystemExit('python3 pitch.py fit  or  python3 pitch.py test')

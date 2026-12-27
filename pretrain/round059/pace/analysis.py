"""Timing summaries and pace tests conditional on an observed arpeggio."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runs import D,Counter,fmean,pstdev,np,log,exp,digest,json,runs,groups,read,us,bisect_left
from collections import defaultdict
from itertools import groupby

def weights(rows):
    per=Counter(r['tag']for r in rows)
    works=Counter()
    for w,m in set(k[:2]for k in per):works.update([w])
    artists=Counter(k[:2]for k in per)
    w=np.array([1./(len(works)*works[r['tag'][0]]*artists[r['tag'][:2]]*per[r['tag']])for r in rows])
    assert abs(w.sum()-1)<1.e-10
    return w

def q(x):return [round(float(v),4) for v in np.quantile(x,[.1,.5,.9])]
def short(f):return round(float(f),6)
def totals(rows):
    n=len(rows)
    out=dict(runs=n,joins=len({(r['tag'],r['site']) for r in rows}),
        sites=len({(r['tag'][0],r['site'])for r in rows}),
        works=dict(Counter(str(r['tag'][0])for r in rows)),players=len({r['tag'][1]for r in rows}),
        takes=len({r['tag']for r in rows}),manual=sum(r['manual'] for r in rows))
    for k in ('turn','repeated','up','chord','other'):out[k]=sum(r[k]for r in rows)
    if n<8:return out
    gaps=[g for r in rows for g in r['gaps']]
    out.update(gaps=q(gaps),step_count=len(gaps),mean_step=q([fmean(r['gaps'])for r in rows]),
        width=q([sum(r['gaps'])for r in rows]),first=q([r['gaps'][0]for r in rows]),
        final=q([r['gaps'][-1]for r in rows]),
        step_cv=q([pstdev(r['gaps'])/fmean(r['gaps'])for r in rows]),
        abs_diff=q([abs(x-y)for r in rows for x,y in zip(r['gaps'],r['gaps'][1:])]),
        final_first=q([r['gaps'][-1]/r['gaps'][0]for r in rows]),
        first_fraction=q([r['gaps'][0]/sum(r['gaps'])for r in rows]),
        quarter_ms=q([r['beat'] for r in rows]),
        denominator_ms=q([r['beat']*4/r['denom'] for r in rows]),
        first_to_bass=q([r['age']for r in rows]),
        overlap=q([g for r in rows for g in r['over']]),
        detached=sum(g<0 for r in rows for g in r['over']),
        at_start=sum(-45<=r['age']<=120 for r in rows),
        final_longer=sum(r['gaps'][-1]>r['gaps'][0] for r in rows))
    return out

def vectors(rows):
    return (np.log([r['beat']/1000 for r in rows]),
            np.log([fmean(r['gaps']) for r in rows]),weights(rows))

def fit(training,hold):
    x,y,w=vectors(training)
    mean_x=w@x
    mean_y=w@y
    def slope(x,y):
        den=w@(x*x)
        return w@(x*y)/den if den>1.e-10 else None
    beta=slope(x-mean_x,y-mean_y)
    def resid(x):
        z=x.copy()
        for t in set(r['tag'][:2]for r in training):
            idx=[j for j,r in enumerate(training) if r['tag'][:2]==t]
            z[idx]-=w[idx]@x[idx]/sum(w[idx])
        return z
    nuisance=slope(resid(x),resid(y))
    models={'constant':0.,'scaled':1.,'slope':beta,'within':nuisance}
    result={'geometric_gap':short(exp(mean_y)),'geometric_quarter':short(exp(mean_x)*1000),'slopes':{},'held':{}}
    for k,b in models.items():
        if b is not None:result['slopes'][k]=short(b)
    for label,rows in hold.items():
        if len(rows)<8:continue
        a,b,t=vectors(rows)
        result['held'][label]={name:short(np.sqrt(t@((b-mean_y-s*(a-mean_x))**2))) for name,s in models.items()if s is not None}
    return result

def profile(training,hold):
    # Scalar CRPS of first attack fraction, conditioned on measured total width.
    # With 2 gaps this is proportional to vector energy score normalized by total width.
    def fractions(rows):return np.array([r['gaps'][0]/sum(r['gaps']) for r in rows])
    p=fractions(training)
    w=weights(training)
    # Compress by weighted quartile, splitting atoms where needed.
    ix=np.argsort(p)
    end=w[ix].cumsum()
    start=end-w[ix]
    midpoints=np.array([4*(p[ix]@np.maximum(0.,np.minimum(end,j+.25)-np.maximum(start,j))) for j in (0,.25,.5,.75)])
    assert abs(np.mean(midpoints)-w@p)<1e-10
    out=dict(quarter_mass_centres=[short(x)for x in midpoints],mean=short(w@p),held={})
    for label,rows in hold.items():
        y=fractions(rows)
        v=weights(rows)
        def crps(x,u):
            values=abs(y[:,None]-x)@u-.5*u@abs(x[:,None]-x)@u
            frac=v@values
            time=v@(values*np.array([sum(r['gaps']) for r in rows]))
            return {'fraction':short(frac),'ms':short(time)}
        unit=np.array([1.])
        out['held'][label]=dict(equal=crps(np.array([.5]),unit),mean=crps(np.array([w@p]),unit),
              empirical=crps(p,w),quartiles=crps(midpoints,np.full(4,.25)))
    return out

def evaluation(rows,total):
    out=dict(screen=total)
    for k,v in groups(rows).items():
        train=[r for r in v if r['tag'][0]<=3]
        hold={str(j):[r for r in v if r['tag'][0]==j]for j in (4,5)}
        data=out[k]={label:totals(sub)for label,sub in {'train':train,**hold}.items()}
        if len(train)>=8:
            data['speed']=fit(train,hold)
            if k in ('short','rise'):data['shape']=profile(train,hold)
    return out

def cross(parts):
    groups=Counter()
    for tag,score,cells,notes in parts:
        times=[n[1]for n in notes]
        label='train'if tag[0]<4 else str(tag[0])
        ix=sorted(j for j,h in cells.items()if not h['multi'])
        for _,continuous in groupby(enumerate(ix),lambda item:item[1]-item[0]):
            block=[j for i,j in continuous]
            if len(block)<2:continue
            keys=[]
            for j in block:
                r=cells[j]
                a,z=(us(r[k])-45000 for k in ('on','end'))
                allow={r['bass']%12}|set(score[j]['parts'][0]['tones'])
                keys.extend((m,t,e,r['bass'],m%12 in allow)for m,t,e in notes[bisect_left(times,a):bisect_left(times,z)] if m>=max(r['bass']+3,48))
            def count(seq):
                if len(seq)<6 or len({r[3]for r in seq})<2:return
                ps=[r[0] for r in seq]
                moves=[b-a for a,b in zip(ps,ps[1:])]
                if len(set(ps))<3 or max(ps)-min(ps)>16 or max(map(abs,moves))<3:return
                groups[label+'_runs']+=1
                if (min(moves)<0<max(moves) or len(set(ps))<len(ps)):
                    groups[label+'_moving']+=1
                    if all(60000<=b[1]-a[1]<=260000 for a,b in zip(seq,seq[1:])):groups[label+'_even_range']+=1
            seq=[]
            for i,r in enumerate(keys):
                m,t,e,b,legal=r
                compact=(i>0 and t-keys[i-1][1]<16000 or i+1<len(keys) and keys[i+1][1]-t<16000)
                allow=legal and e-t>=20000 and not compact
                if seq and (not allow or t-seq[-1][1]>320000 or not 2<=abs(m-seq[-1][0])<=12):
                    count(seq)
                    seq=[]
                if allow:seq.append(r)
            count(seq)
    return dict(groups)

def main():
    assert digest(D/'PLAN.md')=='8c014c9b89ab129da0c87f5d3a86e0161f5840a64bca18e965e7dc93a25f5b95'
    loader=D.parent/'contacts/observations.py'
    assert digest(loader)=='6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3'
    parts=read()
    out=dict(sources={p.name:digest(p) for p in [loader,D/'PLAN.md',D/'CROSS.md',*sorted(D.glob('*.py'))]})
    out['primary']=evaluation(*runs(parts))
    out['stricter']=evaluation(*runs(parts,compact=25000))
    out['onward']=evaluation(*runs(parts,anticipate=0))
    out['cross']=cross(parts)
    (D/'results.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    print(out['primary']['rise'])
    print(out['primary']['longer'])
    print(out['cross'])

if __name__=='__main__':main()

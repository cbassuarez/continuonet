"""Fixed timing analysis on the source catalogue. Output includes no note streams."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passages import *
from statistics import mean

PINS=dict(zip(('find60.py','passages.py','validate.py','LOCK.md'),(
'a6e75e64d59bc488644747895606fae4c75d445f47a39ae8be8206fc341b4663',
'4fa69fd02a536c9f5d18aee50824753906835399acd6df3099ef4f7bf47ed5ca',
'aa54f32e178c9975389e1bbdbe2e8eb2bd3e90319fc5f2a58b2af6c5ca850620',
'9ab649be0b1afdd28fa5d802f9db7cd2e942939c9fa725e3a09563d7e129f0d2'),strict=True))

def strict(x,pool):
    keep=[]
    for r in pool:
        match,extra,err,med,z=clocks(x,r)
        if not extra and err<=12 and all(np.diff(z)>0) and np.max(abs(z-r[:,0]))<=.025:
            keep.append(r)
    return unique(keep)

def checks(x,r,profile):
    z=clocks(x,r)[-1]
    dt=np.diff(z)*1000
    flat=np.repeat(profile['median_ms'],len(dt))
    phase=np.concatenate([np.repeat(m,len(part))for part,m in zip(np.array_split(dt,3),profile['thirds_ms'])])
    direction=np.where(np.diff(r[:,1])>0,profile['up_ms'],profile['down_ms'])
    return {key:round(float(abs(np.log(dt/pred)).mean()),5)
            for key,pred in [('flat',flat),('phase',phase),('direction',direction)]}

def count(k,profile):
    x,e,shift=load(k)
    hits=centers(e)
    pool=candidates(hits)
    loose=unique(pool)
    good=strict(x,pool)
    high=strict(x,candidates(centers(e,.56)))
    traces=[]
    for r in good:
        stats=measure(x,r,shift)
        assert stats['strict']
        if profile is not None:stats['mae_log']=checks(x,r,profile)
        traces.append(stats)
    all_r=[measure(x,r,shift)for r in loose]
    times=[]
    for r in loose:
        t=r[:,0]
        # Use the same candidates and broadband detector under each time shift.
        if t[0] < 1.7 or t[-1]+1.7>=len(x)/s.RATE:continue
        q=flux(x,t[0]-1.3,t[-1]+1.3)
        if not len(q):continue
        def hits_at(offset):
            return int((np.min(abs(t[:,None]+offset-q[None,:]),axis=1)<=.025).sum())
        times.append([len(t),hits_at(0),sum(hits_at(d)for d in (-1.21,-.73,-.35,.35,.73,1.21))])
    vals=np.sum(times,axis=0).tolist() if times else [0,0,0]
    credit={name:r for name,r in CAT[k].items()if name in ('player','composer','work','album','license','sha256','url')}
    return dict(**credit,analyzed_s=round(len(x)/s.RATE,3),harmonic_maximal=len(loose),
                tentative=[r for r in all_r if r['probable']],strict=traces,strict_high=[describe(r) for r in high],
                timing=dict(eligible=vals[0],hit=vals[1],shifted=vals[2]))

def aggregate(rows):
    arcs=[r for d in rows for r in d['strict']]
    stats=dict(tracks=len(rows),maximal=sum(d['harmonic_maximal']for d in rows),
               tentative=sum(len(d['tentative'])for d in rows),strict=len(arcs),
               strict_high=sum(len(d['strict_high'])for d in rows),
               tracks_with_strict=sum(bool(d['strict'])for d in rows))
    t={name:sum(v['timing'][name]for v in rows)for name in ('hit','eligible','shifted')}
    if t['eligible']:
        t['raw_fraction']=round(t['hit']/t['eligible'],4)
        t['shifted_fraction']=round(t['shifted']/t['eligible']/6,4)
    stats['timing']=t
    if arcs and 'mae_log' in arcs[0]:
        stats['work_mean_mae_log']={k:round(mean(mean(r['mae_log'][k]for r in v['strict'])for v in rows if v['strict']),5)
                                   for k in ('flat','phase','direction')}
    return stats

def main():
    assert all(sha256((D/k).read_bytes()).hexdigest()==h for k,h in PINS.items())
    report={'pins':PINS,'stats':{},'tracks':{}}
    profile=None
    for name,ids in [('development',DEV),('held',HELD)]:
        for k in ids:
            row=count(k,profile)
            row['group']=name
            report['tracks'][k]=row
            print(k,row['harmonic_maximal'],len(row['tentative']),len(row['strict']),len(row['strict_high']),flush=True)
        stats=aggregate([report['tracks'][k]for k in ids])
        report['stats'][name]=stats
        print(name,stats,flush=True)
        if name=='development':
            profile,=[r for row in report['tracks'].values() for r in row['strict']]
        for musician in sorted(set(CAT[k]['player']for k in ids)):
            report['stats'][musician]=aggregate([report['tracks'][k]for k in ids if CAT[k]['player']==musician])
    (D/'results.json').write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=1)+'\n')

if __name__=='__main__':main()

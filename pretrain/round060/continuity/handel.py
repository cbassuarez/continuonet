"""Two designated regions of HWV430 only. Post hoc acoustic correspondence."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from pair import *
sys.path.insert(0,str(D.parent/'recordings'))
import measure
IDS=('i15_71639','w15_a3_11')
def read(k):
    x,ev,meta=measure.source(k)
    c,h=measure.transients(x)
    pitches,strong=measure.comb(x,c,k)
    bank=measure.attacks(ev,c,h)
    shifts=json.loads((V/'corpus14/peaks'/(k+'.json')).read_bytes())['offset']
    assert abs(len(x)/R-meta["seconds"])<.01
    return x,[(float(t),int(m),float(h0),float(b)) for t,m,h0,b in ev],meta,c,h,pitches,bank,masks(shifts)
def bright(seq,c,h,pred):
    t=np.array([a-.00375 for a,*_ in seq])
    v=np.array([m for a,m,*_ in seq])
    ix=measure.match(t,c)
    ok=np.abs(c[ix]-t)<=.018
    strong=c[h>=.55]
    extra=strong.searchsorted(c[ix][1:])-strong.searchsorted(c[ix][:-1],side='right')
    gaps=np.diff(c[ix])*1e3
    good=ok[:-1]&ok[1:]&(gaps>0)&(extra==0)
    return dict(n=len(t),matched=int(ok.sum()),same=int((ok&(pred[ix]==v)).sum()),
                extra=int((extra>0).sum()),good=int(good.sum())),good,gaps
def aligned(seq,pos,pool,shift):
    out=[];ids=[]
    for i,((t,m,*_),target) in enumerate(zip(seq,pos,strict=True)):
        near=[row for row in pool if row[1]==m+shift and abs(row[0]-target)<=.065 and (not out or row[0]>out[-1][0]+.035)]
        if near:out.append(max(near,key=lambda row:row[2]-.8*abs(row[0]-target)));ids.append(i)
    assert [tuple(x) for x in match(seq,pos,pool,shift)]==[tuple(x) for x in out]
    return out,ids
def timing(seq):
    return [round(float(v),2) for v in (min(seq),st.median(seq),max(seq))] if len(seq) else None
def main():
    assert __debug__ and sys.dont_write_bytecode
    a,b=map(read,IDS)
    x,ev,src,c,h,pitch,bank,mask=a
    y,ev2,dest,c2,h2,pitch2,_,mask2=b
    first=json.loads((HOME/'round060/recordings/i15_71639.json').read_bytes())['accepted']
    assert len(first)==2 and not json.loads((HOME/'round060/recordings/w15_a3_11.json').read_bytes())['accepted']
    heads=[]
    for dt in (.025,.04):
        u,v=profile(ev,len(x)/R,dt),profile(ev2,len(y)/R,dt)
        shift=tune(u,v)
        heads.append((dt,shift,warp(u,v,dt,shift)))
    assert heads[0][1]==heads[1][1]
    pool=[z for z in ev2 if z[2]>=.30 and z[3]>.038]
    groups=measure.movements(bank)[1]
    results=[]
    for p in first:
        lo,hi=p['seconds']
        g,=[g for g in groups if abs(bank['t'][g[0][0]]-.00375-lo)<.002 and abs(bank['t'][g[-1][1]]-.00375-hi)<.002]
        ids=range(g[0][0],g[-1][1]+1)
        seq=[(float(bank['t'][i]),int(bank['p'][i]),float(bank['h'][i]),float(bank['other'][i])) for i in ids]
        assert len(seq)==p['strikes']
        pos,alt=[[curve[round(t/dt)] for t,*_ in seq] for dt,_,curve in heads]
        err=float(st.median(abs(m-n) for m,n in zip(pos,alt)))
        matched,indices=aligned(seq,pos,pool,shift)
        counts=[len(match(seq,[t+lag for t in pos],pool,shift)) for lag in (-.52,.52)]
        q=dict(source=p['seconds'],region=[round(float(pos[0]),3),round(float(pos[-1]),3)],source_n=len(seq),aligned=len(matched),
            minus=counts[0],plus=counts[1],warp_error_ms=round(err*1e3,1),passed=False,partial=[])
        a0,valid0,g0=bright(seq,c,h,pitch)
        assert a0['matched']==p['matched'] and a0['same']==p['same'] and a0['good']==p['kept']
        q['source_bright']=a0
        if len(matched)>=2:
            a1,valid1,g1=bright(matched,c2,h2,pitch2)
            q['target_bright']=a1
            out=corroborate(y,matched,mask2)
            q['matched_acoustic']=dict(attacks=int(out['matched']),rank2=out['rank2'],extra=int(out['extra']),shifted=int(out['shifted']))
            ok=(len(matched)==len(seq) and out['matched']>=.85*len(seq) and out['rank2']>=.7*len(seq)
                and out['extra']<=1 and err<.05 and all(len(matched)>n for n in counts))
            q['passed']=bool(ok)
            if ok:
                q['source_ms']=timing(g0[valid0])
                q['target_ms']=timing(np.diff(out['times'])*1e3)
            eligible=[j==i+1 and valid0[i] and valid1[k] for k,(i,j) in enumerate(zip(indices,indices[1:]))]
            end=0
            while end<len(eligible):
                if not eligible[end]:end+=1;continue
                start=end
                while end<len(eligible) and eligible[end]:end+=1
                if end-start>=3:
                    q['partial'].append(dict(gaps=end-start,source_ms=timing(g0[indices[start]:indices[end]]),
                              target_ms=timing(g1[start:end]),source=[round(seq[indices[start]][0],3),round(seq[indices[end]][0],3)],
                              target=[round(float(matched[start][0]),3),round(float(matched[end][0]),3)]))
        results.append(q)
    report=dict(protocol=digest(D/'HANDEL.md'),code=digest(D/'handel.py'),method=digest(D/'pair.py'),
                measure=digest(Path(measure.__file__)),credits=[src,dest],rows=results)
    write(D/'handel.json',report)
    print(results)
if __name__=='__main__':main()

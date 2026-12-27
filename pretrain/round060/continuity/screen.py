"""Screen pitch-continuity estimates in two named recorded-performance collections."""
from pathlib import Path
import collections,os,sys,json,hashlib,statistics as st
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
D=Path(__file__).resolve().parent
HOME=D.parents[2]/'local'
V=HOME/'work/v15'
A='Fernando De Luca';B='John Gibbons'
PARTS={'train':('imslp',A,[f'i15_fr{i:02}' for i in range(1,13)]),
       'held':('commons',B,[f'w15_a130_{i:02}' for i in range(1,8)]+[f'w15_a131_{i:02}' for i in range(1,15)])}
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def inputs(part):
    folder,name,ids=PARTS[part]
    root=V/'corpus15'/folder
    meta=json.loads((root/'index.json').read_bytes())
    for ident in ids:
        item=meta[ident]
        assert item['player']==name and item['license'] in ('CC0 1.0','CC BY 3.0')
        peaks=V/'corpus14/peaks'/(ident+'.json')
        info=json.loads(peaks.read_bytes())
        source=root/(ident+'.mp3')
        assert info['source']==source.name and digest(source)==info['sha256']==item['sha256']
        yield ident,item,info,source
def grouped(ev,cut):
    first=None
    group=[]
    def best(group):
        t,m,w,b=max(group,key=lambda x:x[2])
        rival=max([0.]+[r for a,n,r,v in group if n!=m and v>.05])/w
        return t,m,w,rival
    for row in ev:
        t,m,w,b=row
        if w<.28 or b<.038:continue
        if group and t-first>.035:
            v=best(group)
            if v[2]>=cut:yield v
            group=[]
        if not group:first=t
        group.append(row)
    if group and (v:=best(group))[2]>=cut:yield v
CHORDS=[{(pc+note)%12 for note in notes} for pc in range(12)
        for notes in ((0,4,7),(0,3,7),(0,3,6),(0,4,8),(0,4,7,10),(0,3,7,10),(0,3,6,9),(0,3,6,10))]
def sweeps(seq):
    values=[r[1] for r in seq]
    out=[];start=0;sign=0
    for i,(x,y) in enumerate(zip(values,values[1:])):
        s=(y>x)-(y<x)
        if s!=sign:
            if i-start>=2:out.append((start,i,sign))
            start=i;sign=s
    if len(seq)-1-start>=2:out.append((start,len(seq)-1,sign))
    return out
def valid(seq,rivals=.22):
    m=[x[1] for x in seq]
    if max(m)-min(m)<7 or max(m)-min(m)>30 or len(set(m))==len(seq):return
    leaps=[abs(a-b) for a,b in zip(m,m[1:])]
    if sum(x>=3 for x in leaps)<.7*len(leaps):return
    if max(leaps)>16 or min(leaps)<2:return
    moves=sweeps(seq)
    if len(moves)<2:return
    cells=[]
    for lo,hi,sign in moves:
        good=0
        for i in range(lo,hi-1):
            pcs={x%12 for x in m[i:i+3]}
            if len(pcs)==3 and any(pcs<=chord for chord in CHORDS):good+=1
        if good:cells.append((lo,hi,sign))
    if len(cells)<2:return
    if sum(hi-lo for lo,hi,sign in cells)<.65*(len(seq)-1):return
    if sum(x[-1]>.72 for x in seq)>rivals*len(seq):return
    if st.median(x[2] for x in seq)<.65:return
    return cells
def runs(events,cut=.47,rivals=.22):
    groups=list(grouped(events,cut)); matches=[]
    a=0
    for i,v in enumerate(groups):
        if i:
            q=groups[i-1]
            if not .048<=v[0]-q[0]<=.32 or not 2<=abs(v[1]-q[1])<=16:a=i
        if i+1-a<6:continue
        for j in range(a,i-4):
            seq=groups[j:i+1]
            if cells:=valid(seq,rivals):
                matches.append((j,i,seq,cells));break
    mentions=set()
    for j,i,seq,cells in sorted(matches,key=lambda x:(x[0]-x[1],x[0])):
        used=set(range(j,i+1))
        if mentions.isdisjoint(used):
            mentions.update(used);yield seq,cells
if __name__=='__main__':
    for ident,meta,info,source in inputs('train'):
        print(ident,[(cut,len(rr:=list(runs(info['events'],cut))),max([len(s) for s,c in rr],default=0)) for cut in (.39,.47,.55)])

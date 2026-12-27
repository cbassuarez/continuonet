"""Inspect complete measures in the prior two-staff ledger. No stored pitch paths."""
from pathlib import Path
import json,sys,gzip
from collections import Counter,defaultdict
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round098')]
import span112 as span
from editions98 import validated,play,digest,load
from pulse98 import signature
def spans(keys,lo,hi):
    """Coalesce support intervals first. Separate floor attacks within each."""
    lower=sorted((n.on,min(hi,n.off),n.m)for n in keys if n.staff==2 and lo<=n.on<hi)
    covers=[]
    for a,b,m in lower:
        if not covers or covers[-1][1]<a:covers.append([a,b,[]])
        region=covers[-1]
        region[1]=max(region[1],b)
        region[2].append((a,b,m))
    for s,stop,rows in covers:
        points=[];active=[];i=0
        while i<len(rows):
            x=rows[i][0]
            active=[(t,p)for t,p in active if t>x]
            on=[]
            while i<len(rows)and rows[i][0]==x:
                y,end,p=rows[i];i+=1
                active.append((end,p));on.append(p)
            m=min(on)
            if m==min(p for t,p in active):points.append((x,m))
        if points:yield points,stop

def bars(p,skip):
    hidden={r.bar for r in p.keys if 'hidden'in r.flags or 'cue'in r.flags}
    last=None;active=[]
    for j,b in enumerate(p.bars):
        sig=b.n,b.d
        try:shape=signature(*sig)
        except ValueError:shape=None
        if last!=sig and active:
            yield active;active=[]
        if b.short or j in hidden or not shape:
            if active:yield active;active=[]
            skip['partial'if b.short else'cue'if j in hidden else'unsupported']+=1
            last=None;continue
        active.append(b)
        last=None if b.repeat else sig
    if active:yield active

def extract(q,p,skip):
    result=[]
    notes=sorted((n.on,n.off,n.m,n.voice) for n in p.keys if n.staff==1)
    index=0;ongoing=[]
    for group in bars(p,skip):
        lo=group[0].at;hi=group[-1].end
        count,u,compound=signature(group[0].n,group[0].d);unit=round(u*q)
        assert hi-lo==unit*count*len(group)
        for points,stop in spans(p.keys,lo,hi):
            stream=[]
            for j,(x,m)in enumerate(points):
                nxt=points[j+1]if j+1<len(points)else None
                end=nxt[0]if nxt else stop
                ongoing=[t for t in ongoing if t[1]>x]
                while index<len(notes)and notes[index][0]<end:
                    r=notes[index];index+=1
                    if r[1]>x:ongoing.append(r)
                before=m-points[j-1][1]if j else None
                after=nxt[1]-m if nxt else None
                base=span.lower(count,compound,((x-lo)%(count*unit))/unit,(end-x)/unit,before,after)
                outcome=span.upper(ongoing,x,end,unit)
                stream.append([base,outcome])
            if stream:result.append(stream)
    return result
def pins():
    return {k:digest(D/k)for k in ('PLAN.md','extract112.py','span112.py')}|{'ledger':digest(D.parent/'round098/editions.json')}
def save(k,o):
    (D/(k+'.json')).write_text(json.dumps(o,indent=1,allow_nan=False)+'\n')
def file(arm):return L/(arm+'.json.gz')
def read(arm):
    doc=load(D/(arm+'.json'))
    s=gzip.decompress(file(arm).read_bytes())
    assert sha256(s).hexdigest()==doc['digest']and pins()==doc['pins']
    return json.loads(s)
def capture(arm):
    assert arm in ('fit','work','composer','check')
    if arm=='check':assert (D/'lock.json').exists()
    rows=validated();data={};counts=Counter();skip=Counter();by=defaultdict(Counter)
    for k,r in rows.items():
        if r['arm']!=arm or 'drop'in r:continue
        assert 'creativecommons.org/publicdomain/'in r['license']and r['work'].lower()!='bwv988'
        q,p=play(k,r)
        series=extract(q,p,skip)
        if not series:continue
        name=r['author']+'/'+r['work']
        data[k]=dict(group=name,strict=r.get('strict',False),staves=series)
        tally=Counter()
        for stream in series:
            for j,(base,y)in enumerate(stream):
                n,ring,chord,line,linked,turn,wide=y
                tally.update(dict(spans=1,whole=1-int(base[13]),held=int(not n and ring),silent=int(not n and not ring),
                    isolated=int(n==1),busy=int(n>=3),line=line,voice=linked,turn=turn,leap=wide))
                if j:
                    was=stream[j-1][1]
                    if was[0]>=3 and n>=3:
                        label='continued'if was[3]else'afterOther'
                        tally[label]+=1;tally[label+'Line']+=line
        by[name].update(tally);counts.update(tally)
    L.mkdir(exist_ok=True,parents=True)
    raw=json.dumps(data,sort_keys=True,separators=(',',':')).encode()
    file(arm).write_bytes(gzip.compress(raw,mtime=0))
    save(arm,dict(pins=pins(),digest=sha256(raw).hexdigest(),groups=len(by),editions=len(data),
        counts=counts,skip=skip,by=by))
    print(arm,len(data),len(by),counts,flush=True)
if __name__=='__main__':
    for arm in sys.argv[1:]:capture(arm)

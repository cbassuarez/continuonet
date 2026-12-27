"""From two-staff sources retain only pulse classes and anonymous binary cues locally."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import gzip,json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from editions98 import L,load,digest,play,validated
from pulse98 import NAMES,SIDES,hear,foot,signature

def extract(q,p):
    notes=sorted((r.on,r.off,r.m,r.staff)for r in p.keys)
    hidden={r.bar for r in p.keys if set(r.flags)&{'cue','hidden'}}
    start=0;active=[];last=None;seq=[];skip=Counter()
    for j,b in enumerate(p.bars):
        sig=b.n,b.d
        try:count,unit,_=signature(*sig)
        except ValueError:
            last=None;skip['unsupported']+=1;continue
        if b.short or j in hidden:
            last=None;skip['incomplete'if b.short else'cueOrHidden']+=1;continue
        w=round(q*unit)
        assert b.end-b.at==count*w
        if last!=sig:
            seq.append(dict(n=b.n,d=b.d,cells=[]))
        for h in range(count):
            x=b.at+w*h
            active=[r for r in active if r[1]>=x]
            while start<len(notes)and notes[start][0]<x+w:
                if notes[start][1]>=x:active.append(notes[start])
                start+=1
            groups=[[],[]]
            for a,u,m,staff in active:groups[staff-1].append((a,u,m))
            response=hear(groups[0],x,w)
            low=foot(groups[1],x,w)
            seq[-1]['cells'].append([low,response])
        last=None if b.repeat else sig
    return seq,skip

def group(r):return r['author']+'/'+r['work']
def file(tag):return L/('pulses-'+tag+'.json.gz')
def pins():
    return {f:digest(D/f)for f in ('PLAN.md','editions.json','pulse98.py','observe98.py')}
def capture(tag):
    assert tag in ('fit','work','composer','check')
    if tag=='check':
        assert (D/'lock.json').is_file()
    records=validated();dataset={};counts=Counter();places=defaultdict(Counter)
    rows=[]
    for k,r in records.items():
        if r['arm']!=tag or 'drop'in r:continue
        q,p=play(k,r)
        series,skip=extract(q,p)
        counts.update(skip)
        if not series:
            counts['empty']+=1;continue
        dataset[k]=series
        for s in series:
            sig=f"{s['n']}/{s['d']}"
            for low,t in s['cells']:
                hold=bool(low[2]and not low[3])
                for key in ['all',sig]+(['steady']if hold else[]):
                    z=places[key];z['total']+=1;z[NAMES[t[0]]]+=1
                    z.update(dict(zip(SIDES,t[1:],strict=True)))
                counts['pulses']+=1
        rows.append(group(r))
    plain=json.dumps(dataset,separators=(',',':'),sort_keys=True).encode()
    L.mkdir(exist_ok=True,parents=True)
    file(tag).write_bytes(gzip.compress(plain,mtime=0))
    summary=dict(sources=pins(),rows=sha256(plain).hexdigest(),editions=len(rows),groups=len(set(rows)),
        totals=counts,opportunities=places)
    (D/(tag+'.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(tag,counts,len(set(rows)),places['steady']['total'],flush=True)
def read(tag):
    records=validated()
    summary=load(D/(tag+'.json'))
    assert summary['sources']==pins()
    raw=gzip.decompress(file(tag).read_bytes())
    assert sha256(raw).hexdigest()==summary['rows']
    for k,q in json.loads(raw).items():
        r=records[k]
        assert r['arm']==tag and 'drop'not in r
        for m in q:yield k,group(r),m
if __name__=='__main__':
    for tag in sys.argv[1:]:capture(tag)

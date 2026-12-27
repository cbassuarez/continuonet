"""One actual choice between two other keys, conditional on staying on this grip."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import groupby
import gzip,json,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(P/'round098'))
from editions98 import validated,play,digest,load
ARMS=('fit','work','composer','check')
SHAPES={frozenset((r,(r+a)%12,(r+b)%12))for r in range(12)for a,b in ((3,7),(4,7),(3,6))}
BLOCKED={'hidden','cue','trill-mark','turn','mordent','inverted-mordent','tremolo',
         'inverted-turn','glissando','delayed-turn','fermata','schleifer'}
def shape(grip):
    s=frozenset(k%12 for k in grip)
    span=grip[2]-grip[0]
    if s in SHAPES:return 'triad'if span<12 else 'open'
    if span==12 and len(s)==2 and any(s<=g for g in SHAPES):return 'octave'
    return 'other'if span<=12 else 'wide'

def lines(q,p,staff):
    # Split a run on either side of a simultaneous or overlapping press.
    # Cross complete barlines, provided phase and counted meter remain known.
    seq=[]
    grace={a for a,i,s,*_ in p.grace if s==staff}
    events=sorted((n for n in p.keys if n.staff==staff),key=lambda n:n.on)
    bunch=[(a,list(g))for a,g in groupby(events,key=lambda x:x.on)]
    end=0
    for i,(a,group)in enumerate(bunch):
        n=group[0]
        bar=p.bars[n.bar]
        after=bunch[i+1][0]if i+1<len(bunch)else p.bars[-1].end
        d=n.off-a
        ok=(not bar.short and len(group)==1 and end<=a and n.off<=after and
            not n.tied and 0<d<=q and a not in grace and not set(n.flags)&BLOCKED and
            not any(f.startswith(('shake:','spread:'))for f in n.flags))
        if seq:
            old=seq[-1];prev=p.bars[old.bar]
            if (not ok or old.off!=a or old.off-old.on!=d or old.voice!=n.voice or
                (n.bar!=old.bar and (prev.repeat or n.bar!=old.bar+1 or
                 (bar.n,bar.d,bar.key)!=(prev.n,prev.d,prev.key)))):
                yield seq
                seq=[]
        if ok:seq.append(n)
        end=max(end,max(g.off for g in group))
    if seq:yield seq

def relative(history):
    distinct=[]
    for m in reversed(history[-8:]):
        if m not in distinct:distinct.append(m)
        if len(distinct)==3:break
    if len(distinct)<3:return
    keys=sorted(distinct)
    # The last two must be different. A repeat is counted once as an
    # outcome, then becomes a boundary for the next opportunity.
    past=[]
    for m in reversed(history[-24:]):
        if m not in keys:break
        if past and keys[past[-1]]==m:break
        past.append(keys.index(m))
    if len(set(past))!=3:return
    return keys,''.join(str(i)for i in reversed(past))

def decisions(seq,q,p):
    hist=[]
    for i,n in enumerate(seq):
        hist.append(n.m)
        state=relative(hist)
        if not state:continue
        grip,ranks=state
        if i+1==len(seq):label='ends'
        elif seq[i+1].m==n.m:label='same'
        elif seq[i+1].m not in grip:label='leaves'
        elif seq[i+1].m==hist[-2]:label='returns'
        else:label='through'
        width=n.off-n.on
        fast=int(2*width<=q)
        phase=0
        if i+1<len(seq):
            t=seq[i+1]
            b=p.bars[t.bar]
            unit=(3 if b.n>3 and b.n%3==0 and b.d==8 else 1)*4*q
            # 0 opening, 1 inside beat, 2 other beats. Read at the forecast onset.
            phase=0 if t.on==b.at else 1 if ((t.on-b.at)*b.d)%unit else 2
        yield shape(grip),label,fast,ranks,grip[1]-grip[0],grip[2]-grip[1],phase

def scan(q,p,staff):
    counts=Counter()
    for line in lines(q,p,staff):
        if len(line)<3:continue
        for kind,outcome,fast,x,u,v,where in decisions(line,q,p):
            counts[kind,outcome,fast,x,u,v,where]+=1
    return [[*key,n]for key,n in sorted(counts.items())]

def pins():
    return {str(f.relative_to(P)):digest(f)for f in (D/'PLAN.md',Path(__file__),P/'round098/editions.json')}
def path(arm):return L/(arm+'.json.gz')
def read(arm):
    assert arm in ARMS
    data=json.loads(gzip.decompress(path(arm).read_bytes()))
    assert data['pins']==pins()and arm==data['arm']
    return data['records']

def support(data):
    out={}
    for hand in ('upper','lower'):
        report=defaultdict(Counter);wh=defaultdict(Counter)
        for k,r in data.items():
            for kind,y,fast,x,u,v,phase,n in r[hand]:
                for tag in (kind,'all'):
                    item=report[tag]
                    item['positions']+=n
                    item[y]+=n
                    if y in ('through','returns'):
                        item['binary']+=n
                        item['fast']+=n*fast
                        item['eight']+=n*(len(x)>=8)
                        item['twelve']+=n*(len(x)>=12)
                        item['cycle']+=n*(len(x)>=6 and x[-6:-3]==x[-3:])
                        wh[tag][r['work']]+=n
        for tag,item in report.items():
            item['works']=len(wh[tag])
            item['largest']=max(wh[tag].values(),default=0)
        out[hand]=dict(report)
    return out

def record(arm):
    assert arm in ARMS
    if arm!='fit':assert (D/'LOCK.md').is_file()
    records={}
    for k,r in validated().items():
        if r['arm']!=arm or 'drop'in r:continue
        q,p=play(k,r)
        records[k]=dict(work=r['author']+'/'+r['work'],author=r['author'],
            sha256=r['sha256'],uploader=r['uploader'],upper=scan(q,p,1),lower=scan(q,p,2))
    L.mkdir(exist_ok=True,parents=True)
    packet=dict(pins=pins(),arm=arm,records=records)
    path(arm).write_bytes(gzip.compress(json.dumps(packet,sort_keys=True).encode(),mtime=0))
    z=support(records)
    summary=dict(arm=arm,editions=len(records),workGroups=len({x['work']for x in records.values()}),
                 sha256=digest(path(arm)),pins=pins(),counts=z)
    (D/(arm+'-counts.json')).write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    for h,ss in z.items():print(arm,h,[(k,y['binary'],y['works'],y['cycle'])for k,y in ss.items()])
if __name__=='__main__':record(sys.argv[1])

"""Aggregate pulse labels in memory from previously aligned and licensed ACoRD material."""
from pathlib import Path
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round059/contacts'),str(D.parent/'round098'),str(D.parent/'round099')]
import observations as source
from matrix98 import Examples
import pulse98 as pulse
from editions98 import digest,load
import numpy as np

def groups(mapped):
    rows=[]
    for j,r in sorted(mapped.items()):
        if rows and rows[-1]['position']+1!=j:
            yield rows;rows=[]
        rows.append(r)
    if rows:yield rows
def blocks(rows,notes,stats):
    n,d=map(int,rows[0]['meter'].split('/'))
    period,unit,_=pulse.signature(n,d)
    bar=round(960*unit)*period
    pos=[round(960*rows[0]['quarter_offset'])]
    us=[source.us(rows[0]['on'])]
    low=[]
    for r in rows:
        assert source.us(r['on'])==us[-1]and pos[-1]%bar==round(960*r['quarter_offset'])
        us.append(source.us(r['end']))
        pos.append(pos[-1]+round(960*r['written']))
        assert us[-1]>us[-2]and pos[-1]>pos[-2]
        low.append((pos[-2],pos[-1],r['bass']))
    start=bar if pos[0] else 0
    end=pos[-1]//bar*bar
    stats['aligned']+=len(rows)
    stats['possibleTicks']+=pos[-1]-pos[0]
    if end<=start:
        stats['short']+=1
        return
    def when(x):
        j=min(len(rows)-1,bisect_right(pos,x)-1)
        return us[j]+round((x-pos[j])*(us[j+1]-us[j])/(pos[j+1]-pos[j]))
    lo,hi=when(start),when(end)
    upper=[]
    for m,a,u in notes:
        if not us[0]<=a<hi or u<=lo:continue
        j=bisect_right(us,a)-1
        if m<max(48,rows[j]['bass']+3):
            stats['outOfRange']+=1
            continue
        upper.append((a,u,m))
    stats['upper']+=len(upper)
    stats['usedTicks']+=end-start
    stats['bars']+=(end-start)//bar
    stats['streams']+=1
    w=round(unit*960)
    data=[]
    for x in range(start,end,w):
        y=x+w
        t,b=when(x),when(y)
        assert b>t
        bass=pulse.foot(low,x,w)
        stats['pulses']+=1
        data.append((bass,t,b))
    return n,d,data,upper

def corpus():
    parts=source.read()
    people=sorted({t for (w,t,k),seq,c,n in parts})
    assert len(people)==7
    stats=defaultdict(Counter);result=[]
    for (work,player,take),seq,aligned,notes in parts:
        group=10*work+people.index(player)
        stats[work]['takes']+=1
        for rows in groups(aligned):
            chunk=blocks(rows,notes,stats[work])
            if chunk:result.append((group,chunk))
    assert sum(s['aligned']for s in stats.values())==16122
    return result,dict(stats)
def streams(raw,works,players=range(7),spread=60):
    once=[]
    for k,(group,(n,d,cells,upper))in enumerate(raw):
        if group//10 not in works or group%10 not in players:continue
        values=[]
        for low,a,b in cells:
            high=pulse.hear(upper,a,b-a,spread*1000)
            values.append((low,high))
        once.append((k,group,dict(n=n,d=d,cells=values)))
    return once

def weights(data):
    distinct=Counter(data.group)
    w=np.array([1/distinct[g]for g in data.group])
    return (w/w.sum()).astype('f')
def fingerprint(d):
    return sha256(b''.join(np.ascontiguousarray(v).tobytes()for v in
        (d.x,d.y,d.link,d.group,d.beat))).hexdigest()
def describe(d):
    counts=Counter(d.y[:,:len(pulse.NAMES)].argmax(axis=1))
    return dict(**d.info(),digest=fingerprint(d),rhythms={label:counts[j]for j,label in enumerate(pulse.NAMES)})
def export(dest,record):
    dest.write_text(json.dumps(record,allow_nan=False,indent=1)+'\n')
def describe_data():
    raw,stats=corpus()
    result=dict(protocol=digest(D/'PLAN.md'),code=digest(Path(__file__)),source=digest(Path(source.__file__)),
        counts=stats,groups={})
    for name,works in [('fit',(1,2,3)),('dev',(4,)),('reserved',(5,))]:
        d=Examples(streams(raw,works))
        if name=='reserved':result['groups'][name]=dict(**d.info(),digest=fingerprint(d))
        else:result['groups'][name]=describe(d)
        print(name,d.info())
    export(D/'sample.json',result)
if __name__=='__main__':describe_data()

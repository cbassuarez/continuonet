"""Summarize the upper rhythm at returning low-line figures in screened local editions."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
L=PRE.parent/'local/round070/dance'
sys.path.insert(0,str(PRE/'round059/dance'))
import count as src
o=src.o

def bar(top,low,meter):
    # Only a clear, unique lowest contact or an explicit silence at every change.
    n={'3/4':3,'6/8':2}[meter]
    unit=Q(meter)*4/n
    if any(v[2]or v[3]or v[0]!=meter for v in (top,low)):return
    attack={a/unit for a,b,m,fresh in top[1]if fresh}
    pulses=[]
    for j in range(n):
        inside=sum(j<t<j+1 for t in attack)
        held=any(a<=unit*j<b and (a<unit*j or not fresh)for a,b,m,fresh in top[1])
        pulses.append((int(j in attack),inside,int(held)))
    bass=[]
    for t in sorted({Q(0),*(a/unit for a,b,m,f in low[1]),*(b/unit for a,b,m,f in low[1])}):
        if t==n:break
        active=[(m,a,f)for a,b,m,f in low[1] if a<=t*unit<b]
        m=min((m for m,a,f in active),default=None)
        struck=any(x==m and a==t*unit and f for x,a,f in active)
        if t==0 or m!=bass[-1][1]or struck:bass.append((t,m,int(struck)))
    return dict(upper=pulses,bass=bass)

def key(block):
    events=[(j,t,m,f) for j,r in enumerate(block)for t,m,f in r['bass']]
    line=[v for v in events if v[2]is not None and v[3]]
    if len(line)<2 or len({m for j,t,m,f in line})<2:return None,None
    anchor=line[0][2]
    return tuple((j,t,None if m is None else m-anchor,f)for j,t,m,f in events),anchor

def scan(bars,meter):
    n={'3/4':3,'6/8':2}[meter]
    counts=Counter(bars=len(bars),clear=sum(bool(b)for b in bars))
    rows=[]
    for gap in [2,4,8]:
        # Only the first bar of a matched pair is scored. The following
        # written bass can be read. Its upper part is never used as a feature.
        seen=defaultdict(list)
        run=0
        for i in range(len(bars)-1):
            if not bars[i]or not bars[i+1]:
                seen.clear();run=i+1
                continue
            tag,base=key(bars[i:i+2])
            if tag is None:continue
            past=[(k,a)for k,a in seen[tag]if i-k>=gap]
            seen[tag].append((i,base))
            if not past:continue
            k,a=past[-1]
            events=sum(f for row in bars[k:i]for t,m,f in row['bass'])
            counts[f'match{gap}']+=1
            counts[f'exact{gap}']+=int(a==base)
            # Use the pulse one bar after the remembered one as an equally
            # distant nearby control. No contact from the current bar enters it.
            played=[v for row in bars[max(run,i-2):i]for v in row['upper']]
            for j,target in enumerate(bars[i]['upper']):
                recent=played+bars[i]['upper'][:j]
                if len(recent)<3:continue
                lower=bars[i]['bass']
                on=int(any(t==j and f for t,m,f in lower))
                sub=int(any(j<t<j+1 and f for t,m,f in lower))
                x=dict(gap=gap,lag=i-k,events=events,exact=int(a==base),bar=i,beat=j,
                       bass=[on,sub],recent=recent[-3:],former=bars[k]['upper'][j],
                       displaced=bars[k+1]['upper'][j],target=target)
                rows.append(x)
                counts[f'pulses{gap}']+=1
    return dict(stats=counts,observations=rows)

def run():
    ids=o.selection()
    chosen={k:v[0]for k,v in ids.items()if v[0]['panel']in ('keys','arnold')}
    assert len(chosen)==15
    targets={v['mxl'].lstrip('./'):k for k,v in chosen.items()}
    data={}
    for k,raw in o.sources.members(o.sources.MXL,targets):
        d=chosen[k]
        assert sha256(raw).hexdigest()==d['sha256']and d==src.INFO[k]
        xml=ET.fromstring(o.sources.xml_bytes(raw)).findall('part')
        lo,hi=d['bounds']
        def parse(p,s):
            values=list(o.partbars(k,xml[p-1],s))[lo:hi]
            assert len(values)==hi-lo
            return values
        upper=parse(d['part'],1)
        bass=parse(*src.lower(d))
        result=scan([bar(x,y,d['meter'])for x,y in zip(upper,bass,strict=True)],d['meter'])
        result.update({p:d[p]for p in ('panel','label','composer','meter')})
        data[k]=result
        print(k,result['label'],result['stats'].get('match4',0),flush=True)
    assert set(data)==set(chosen)
    L.mkdir(exist_ok=True,parents=True)
    o.save(L/'observed.json',data)
    counts={k:{z:w for z,w in v.items()if z!='observations'}for k,v in data.items()}
    pins={str(p.relative_to(PRE)):o.digest(p)for p in [D/'PLAN.md',Path(__file__),Path(src.__file__),Path(o.__file__),
        PRE/'round056/dance/editions.json',PRE/'round033/bass/lower.py',PRE/'round025/dances/collect.py']}
    o.save(D/'inventory.json',dict(records=o.digest(L/'observed.json'),works=counts,pins=pins))
if __name__=='__main__':run()

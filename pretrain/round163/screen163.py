"""Count the room for a returning stroke within the already executed passage."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture163 import load,D,L,digest
from audit153 import longest

def groups(s):
    f=s['flow']
    by=defaultdict(list)
    for x in s['keys']:by[x['tick']].append(x['pitch'])
    assert set(f['times'])==set(by)
    return [tuple(sorted(by[t]))for t in f['times']]

def timepoints(s):
    f=s['flow'];step=s['mpb']/960000
    return [(a-s['a'])*step for a in f['times']]
def duration(s):return (s['b']-s['a'])*s['mpb']/960000
def opportunities(s,block=True,*,strokes=None,tail=32):
    """Reject at the earliest obstruction. Intersecting places are alternatives."""
    f=s['flow'];seq=f['pitches'];ticks=f['times']
    n=strokes or (7 if block else 6)
    motion=timepoints(s)
    unit=s['mpb']/960000
    active={t for rule in f['ring66']for t,*_ in rule.get('edits',[])}
    active.update(ticks[r[0]-2]for r in f.get('ring160',[]))
    protected={t for t,*_ in f['draws62']+f['extra62']}
    points=[s['a']+int(q*(s['b']-s['a']))for q in (.18,.82,.84)]
    palette=sorted(set(seq)&set(s['grip']))
    for j in range(len(seq)-n+1):
        hi=j+n
        a=ticks[j];b=ticks[hi-1]
        span=motion[hi-1]-motion[j]
        # Keep the region used by entry, exit, next group forecast and the measured hand.
        if j<4 or hi+4>len(seq):yield 'edge',j;continue
        if f.get('brush69'):yield 'brush',j;continue
        if any(a<=t<=ticks[hi] for t in points):yield 'sample',j;continue
        if not ((602<=span<=790) if block else (452<=span<=598)):
            yield 'duration',j;continue
        if any(ticks[j-1]<=t<=ticks[hi+1]for t in protected):yield 'partner',j;continue
        if any(a<=t<=b for t in active):yield 'ring',j;continue
        if block and (hi+5>len(seq)or any(ticks[hi+1]<t<=ticks[hi+4]for t in protected)):
            yield 'groupHistory',j;continue
        if len(palette)!=3 or max(palette)-min(palette)>12 or min(b-a for a,b in zip(palette,palette[1:]))<3:
            yield 'range',j;continue
        if not set(seq[j:hi])<=set(seq[:j]+palette+seq[hi:]):yield 'lost',j;continue
        if any(a<=r['tick']<=b and 'transfer' in r for r in s['keys']):yield 'transfer',j;continue
        ready=[]
        for triad in (palette,palette[::-1]):
            first=triad[0]
            # Anchor the two clocks. Start and end on one outer member.
            if not (0<abs(first-seq[j-1])<=9 and 0<abs(first-seq[hi])<=9):continue
            ready.append(triad)
        if not ready:yield 'edgePitch',j;continue
        def clear(row):
            # Lower bound 61 ms per step. Last gathering at least 32 ms.
            for r in s['keys']:
                t,off,m=r['tick'],r['end'],r['pitch']
                if m not in row:continue
                if t<a and (a-off)*unit+61*row.index(m)<56: return False
                if t>b and (t-b)*unit<56+tail:return False
            return True
        viable=[o for o in ready if clear(o)]
        if not viable:yield 'reset',j;continue
        if hi+8>len(seq):yield 'tail',j;continue
        yield 'available',dict(j=j,shape=viable,original=seq[j:hi],width=round(span,2),ms=round(motion[j],2))
def shape(s,stats,clock):
    f=s['flow']
    line=f['pitches']
    bands=groups(s)
    t=timepoints(s)
    assert not any(v-u<=60 for u,v in zip(t,t[1:]))
    taps=[i for i,b in enumerate(bands)if len(b)>1]
    alters=[i for i in range(1,len(line)-1)if (line[i]-line[i-1])*(line[i+1]-line[i])<0]
    ups=[i for i in alters if line[i]>line[i-1]]
    clock['gap'].extend(u-v for u,v in zip(t[1:],t))
    clock['crests'].extend(t[u]-t[v]for u,v in zip(ups[1:],ups))
    clock['vertical'].extend(t[u]-t[v]for u,v in zip(taps[1:],taps))
    n,d,j=longest(bands)
    cycle=0 if not n else t[j+n-1]-t[j]
    center=[r for r in f['ring66']if r.get('edits')]
    stats.update(positions=1,leads=len(t),notes=len(s['keys']),partners=len(f['extra62']),
        adds=len(taps),entry2=int(len(bands[0])==2),entry3=int(len(bands[0])==3),
        middle2=sum(len(row)==2 for row in bands[1:]),middle3=sum(len(row)==3 for row in bands[1:]),
        ring66=len(center),ring160=len(f.get('ring160',[])),sweep=int(bool(f.get('brush69'))),
        broken=sum(u==v for u,v in zip(line,line[1:])),peaks=len(ups),reversals=len(alters),
        lasting=int(cycle>3000),noExtra=int(not taps),plain=int(not taps and not f.get('brush69')),
        switch=sum(u['finger']!=v['finger']for u,v in zip(s['keys'],s['keys'][1:])if u['tick']!=v['tick']))
    return cycle

def analyze(data):
    out={}
    for m in ('wave','arc','circle','fan'):
        readings={n:r for n,r in data.items()if r.get('mode')==m}
        stats=Counter();clock=defaultdict(list)
        strength=defaultdict(Counter);eligible=defaultdict(dict)
        for name,r in readings.items():
            past=None
            for s in r['slots']:
                if past is not None:
                    stats['gripChanges']+=int(past['s']+1==s['s']and past['grip']!=s['grip'])
                past=s
                cycle=shape(s,stats,clock)
                clock['grip'].append(duration(s))
                if cycle:clock['cycle'].append(cycle)
                for n,which in ((0,'two'),(1,'block')):
                    rows=list(opportunities(s,n))
                    values=[v for k,v in rows if k=='available']
                    strength[which].update(k for k,v in rows)
                    if not values:continue
                    idx=eligible[which].setdefault(name,{})
                    idx[s['s']]=values
        by={}
        for kind,table in eligible.items():
            valid=0;occupied=0;edges=0;direction=Counter()
            for name,w in table.items():
                occupied+=len(w)
                valid+=int(any(i+2<=k for i in w for k in w))
                for v in w.values():
                    for row in v:
                        edges+=int(any(row['original'][0]==op[0]==row['original'][-1]for op in row['shape']))
                        for o in row['shape']:direction['up'if o[0]<o[1]else 'down']+=1
            by[kind]=dict(places=occupied,readings=len(table),different=valid,sameEdges=edges,sides=direction,
                          locations=digest(table))
        def q(a):
            if not a:return []
            a=sorted(a)
            return [round(a[round((len(a)-1)*t)],3)for t in (0,.1,.5,.9,1)]
        out[m]=dict(readings=len(readings),stats=stats,timeMs={k:q(v)for k,v in clock.items()},
            counts=dict(strength),choices=by,affected=sum(any(s['flow'].get('brush69')for s in r['slots'])for r in readings.values()))
    return dict(calls=len(data),noRoll=sum(not r.get('slots')for r in data.values()),modes=out)
if __name__=='__main__':
    x=analyze(load())
    path=D/'capacity.json'
    if not path.exists():path.write_text(json.dumps(x,sort_keys=True,indent=1)+'\n')
    assert json.loads(path.read_bytes())==x
    for k,p in x['modes'].items():
        print(k,p['readings'],p['stats'])
        print(p['counts'])
        print({kind:(q['readings'],q['places'],q['different'],q['sameEdges'])for kind,q in p['choices'].items()})
        print(p['timeMs'])

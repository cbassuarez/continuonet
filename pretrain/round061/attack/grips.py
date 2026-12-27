"""Read actual upper contacts against measured bass anchors. Keep event details in memory."""
from pathlib import Path
from statistics import median
from math import log2
from collections import Counter,defaultdict
from bisect import bisect_left,bisect_right
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path[:0]=[str(PRE/'round059/contacts'),str(PRE/'round060/entry')]
from observations import read,digest,us
for path,h in [(PRE/'round059/contacts/observations.py','6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3'),
               (PRE/'round060/entry/entry60.py','fb9b0577b5a726267c1b7cb59313d7225b73d21c7060a7e045686adae13c57f2'),
               (D/'PLAN.md','a616529bc6e6df142e9f3b8e77259dcf112c11ea252146a580bba8fca8d15bf8')]:
    assert digest(path)==h
import entry60

def harmony(s):
    return set(s['parts'][0]['tones'])|{s['b']%12}

def grip(rows,prior,anchor,threshold=48000,anticipate=False):
    if not rows:return 'silent'
    if len(rows)==1:return 'single'
    if len(rows) not in (2,3):return 'many'
    keys,t,e=zip(*rows)
    if len(set(keys))!=len(keys)or max(keys)-min(keys)>12:return 'spacing'
    if not anticipate and t[0]<anchor:return 'early'
    edge=max(t[-1],anchor)+32000
    if min(e)<edge:return 'short'
    width=t[-1]-t[0]
    span=threshold if len(rows)==2 else 48000
    kind='compact'
    if width>=span:
        steps=[y-x for x,y in zip(keys,keys[1:])]
        kind='irregular'
        if all(y-x>=8000 for x,y in zip(t,t[1:])):
            if min(steps)>0:kind='up'
            if max(steps)<0:kind='down'
    earlier=[n for n in prior if n[2]>anchor]
    kept=[n for n in earlier if n[2]>=edge]
    return dict(keys=set(keys),sounding=set(keys)|{p for p,a,z in kept},
        width=width,kind=kind,swept=kind in ('up','down'),
        down=kind=='down',first=t[0],last=t[-1],rows=rows,
        entry={p for p,a,e in earlier},kept={p for p,a,e in kept},edge=edge,held_rows=tuple(kept),threshold=threshold)

def relation(a,b):
    if a==b:return 'same'
    if len(a)<len(b):return 'expanded'
    if len(a)>len(b):return 'reduced'
    if len(a-b)==1:return 'step' if abs(next(iter(a-b))-next(iter(b-a)))<=2 else 'other_one'
    return 'other'

def pair(a,b,tag,i,anchor,change,harmonic,seamless,allowed,manual):
    common=a['keys']&b['keys']
    spans=[t-y for m,x,y in a['rows'] for p,t,e in b['rows'] if m==p]
    assert len(spans)==len(common)
    gap=b['first']-a['first']
    clearance=b['first']-max(e for m,t,e in a['rows'])
    return dict(source=(a,b),tag=tag,site=i,movement=relation(a['keys'],b['keys']),support=relation(a['sounding'],b['sounding']),
        sw1=a['swept'],sw2=b['swept'],kind1=a['kind'],kind2=b['kind'],
        n1=len(a['keys']),n2=len(b['keys']),width1=a['width']/1000,width2=b['width']/1000,
        incoming=bool(b['entry']),carry=bool(b['kept']),old_carry=bool(a['sounding']&b['kept']),
        released=max(e for m,t,e in a['rows'])<=anchor,
        clearance=clearance/1000,full=clearance>=50000,
        reset=bool(spans and min(spans)>=50000),shared=bool(common),gap=gap/1000,change=change,
        harmony=harmonic,clean=seamless,allowed=allowed,manual=manual)

def profile(history):
    return entry60.signature(history,2)+entry60.signature(history,3)+[sum(v[4]for v in history)/(len(history)+3)]

def follow(parts,threshold=48000,anticipate=False):
    rows=[];donors=defaultdict(list)
    exposure=defaultdict(Counter)
    for tag,score,cells,notes in parts:
        times=[n[1]for n in notes]
        groups={}
        history=[]
        periods=[]
        c=exposure[tag[0]]
        for i,r in sorted(cells.items()):
            t,z=us(r['on']),us(r['end'])
            if i-1 not in cells:history=[];periods=[]
            start=bisect_left(times,t-60000);stop=bisect_right(times,min(t+240000,z-61000))
            high=max(48,r['bass']+3)
            hits=[n for n in notes[start:stop]if n[0]>=high]
            past=[n for n in notes[:start]if n[0]>=high and n[2]>t]
            b=grip(hits,past,t,threshold,anticipate)
            c['intervals']+=1
            if type(b)==dict:
                c['grips']+=1
                donors[(tag[0],tag[1],i,len(b['keys']))].append((tag[2],gesture(b)))
                groups[i]=(b,profile(history))
            if i-1 in groups:
                a,prefix=groups[i-1]
                old=cells[i-1]
                c['pairs_seen']+=1
                if a['swept']:
                    c['after_spread']+=1
                    c['second_'+(b['kind']if type(b)==dict else b)]+=1
                if type(b)==dict:
                    assert old['end']==r['on']and old['anchors'][1]==r['anchors'][0]
                    low=max(48,min(old['bass'],r['bass'])+3)
                    middle=notes[bisect_right(times,a['last']):bisect_left(times,b['first'])]
                    clean=not any(m>=low for m,u,e in middle)
                    s=score[i-1];h=score[i]
                    harm=None if r['multi'] or old['multi'] else harmony(s)==harmony(h)
                    supported=harm is not None and all(m%12 in harmony(x)for x,v in ((s,a),(h,b))for m in v['keys'])
                    row=pair(a,b,tag,i,t,old['bass']!=r['bass'],harm,clean,supported,r['source']!='auto')
                    row['between']=middle
                    # All predictor groups except the intended fresh pitch set are observable
                    # at the new bass. No future release, target width or order.
                    keys=b['keys'];width=max(keys)-min(keys)
                    base=[log2(old['written']),log2(r['written']),log2(median(periods[-6:])),
                       int(r['downbeat']),int(r['pulse']),int(r['marked']),
                       min(1,abs(r['bass']-old['bass'])/7),int(row['change']),int(harm==True),int(harm is None),
                       len(keys)-2,width/12,min(2,len(b['entry']))/2]
                    prior_clear=not any(m>=low for m,u,e in notes[bisect_right(times,a['last']):bisect_left(times,t)])
                    shape=[len(a['keys'])-2,len(a['keys']&keys)/3,
                           int(row['movement']in ('step','other_one')),int(row['movement']=='same'),
                           min(1,sum(min(abs(p-k)for p in a['keys'])for k in keys)/(12*len(keys))),
                           int(prior_clear)]
                    row.update(base=base,profile=prefix,shape=shape,gesture=gesture(a))
                    rows.append(row)
            if not anticipate:
                contacts=[(m,(v-t)/1e6,(min(u,z)-t)/1e6)for m,v,u in notes[:bisect_left(times,z)]if u>t]
                history.append(entry60.observe(r['bass'],(z-t)/1e6,contacts))
            periods.append(r['seconds']/r['written'])
    assert sum(v['intervals']for v in exposure.values())==16122
    return rows,donors,exposure

def gesture(a):return [int(a['swept']),int(a['down']),a['width']/100000]

def inside(parts,threshold=48000):
    rows=[];c=defaultdict(Counter)
    for tag,score,cells,notes in parts:
        times=[n[1]for n in notes]
        count=c[tag[0]]
        for i,r in cells.items():
            if r['multi'] or r['seconds']<.65:continue
            count['long']+=1
            t,z=us(r['on']),us(r['end'])
            high=max(48,r['bass']+3)
            start=bisect_left(times,t)
            hits=[v for v in notes[start:bisect_right(times,z-61000)] if v[0]>=high]
            if not hits or hits[0][1]>t+120000:continue
            x=hits[0][1]
            early=[v for v in hits if v[1]<=x+180000]
            before=[v for v in notes[:start]if v[0]>=high and v[2]>t]
            a=grip(early,before,t,threshold)
            if type(a)!=dict:continue
            count['first']+=1
            count['sweep_first']+=int(a['swept'])
            if len(early)==len(hits):continue
            second=hits[len(early):]
            q=second[0][1]
            if not 210000<=q-x<=760000:continue
            count['entry']+=1
            later=[v for v in second if v[1]<=q+180000]
            b=grip(later,before+early,q,threshold)
            if type(b)!=dict:
                count['second_'+b]+=1
                continue
            valid=all(k%12 in harmony(score[i])for k in a['keys']|b['keys'])
            rows.append(pair(a,b,tag,i,q,False,True,True,valid,r['source']!='auto'))
            count['pairs']+=1
    return rows,c

def counts(rows):
    return dict(n=len(rows),works=sorted({v['tag'][0]for v in rows}),
        people=len({v['tag'][1]for v in rows}),takes=len({v['tag']for v in rows}),
        positions=len({(v['tag'][0],v['site'])for v in rows}))

def double(r):return r['sw1'] and r['sw2']
def flipped(r):return double(r)and r['kind1']!=r['kind2']
if __name__=='__main__':
    parts=read()
    rows,donors,flow=follow(parts)
    other,c=inside(parts)
    for group,data in [('across',rows),('within',other)]:
        for w in (0,4,5):
            sub=[r for r in data if (r['tag'][0]<=3 if not w else r['tag'][0]==w)]
            print(group,w,counts(sub),sum(r['sw1']for r in sub),Counter((r['kind1'],r['kind2'])for r in sub if double(r)))

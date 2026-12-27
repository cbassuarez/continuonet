"""Inventory vertical upper attack groups conditional on an already intended attack."""
from pathlib import Path
import sys,json
from itertools import groupby
from math import log
from statistics import median
from collections import Counter,defaultdict
from bisect import bisect_left
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round059/contacts'))
from observations import read,digest,us
assert digest(D/'PLAN.md')=='a34972df6b6155f7b3f96092ec04fc3e871ce561ff11d4257b12832ec2f94653'
assert digest(D.parents[1]/'round059/contacts/observations.py')=='6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3'

def group(notes,width=24000):
    i=0
    while i<len(notes):
        k=i+1
        while k<len(notes) and notes[k][1]-notes[i][1]<=width:k+=1
        yield notes[i:k]
        i=k

def label(rows,start,end,lead):
    notes,t,u=zip(*rows)
    if lead and t[0]-start<48000:return 'anticipation'
    if t[-1]>end-60000:return 'edge'
    if len(rows)>3:return 'many'
    if len(set(notes))!=len(notes):return 'double'
    if max(notes)-min(notes)>12:return 'reach'
    if min(u)-t[-1]<32000:return 'short'
    return ('one','two','three')[len(rows)-1]

def run_length(seq):
    j=0
    while j<len(seq):
        if not seq[j]['valid']:
            j+=1
            continue
        k=j+1
        while k<len(seq) and seq[k]['close']:k+=1
        for i in range(j,k):
            seq[i]['length']=k-j
            seq[i]['rank']=i-j+1
        j=k

def collect(parts,width=24000):
    entries=[]
    stat=defaultdict(Counter)
    for tag,score,cells,notes in parts:
        w,player,take=tag
        split='train' if w<=3 else str(w)
        tally=stat[split]
        on=[z[1]for z in notes]
        assert on==sorted(on)
        prev=None
        history=[]
        for i,r in sorted(cells.items()):
            tally['intervals']+=1
            a,b=us(r['on']),us(r['end'])
            cutoff=max(48,r['bass']+3)
            idx=bisect_left(on,a);stop=bisect_left(on,b)
            prior=[(m,t,u)for m,t,u in notes[:idx]if m>=cutoff and (u>a or t>a-48000)]
            keys=[z for z in notes[idx:stop] if z[0]>=cutoff]
            if not keys:
                tally['no_attacks']+=1
                if any(u>a for m,t,u in prior):tally['only_held']+=1
            lead=any(t>=a-48000 for m,t,u in prior)
            harmony=None if r['multi'] else set(score[i]['parts'][0]['tones'])|{r['bass']%12}
            seq=[]
            if prev is None or i-1!=prev['position']:history=[]
            for g in group(keys,width):
                t=g[0][1]
                musicianship=label(g,a,b,lead)
                tally[musicianship]+=1
                valid=musicianship in ('one','two','three')
                chord=bool(harmony is not None and all(m%12 in harmony for m,x,u in g))
                older=seq[-1]if seq else None
                elapsed=t-a
                gap=t-older['t']if older else None
                moving=bool(valid and older and older['valid'] and 77000<=gap<=236000)
                held=sorted({m for m,x,u in prior if u>t})
                lag=history[-1] if history else None
                mid=median(x[0]for x in g)
                row=dict(tag=tag,w=w,s=split,position=i,t=t,elapsed=elapsed,gap=gap,close=moving,
                     fast=moving and gap<=145000,run=moving and harmony is not None,
                     first=not seq,late=elapsed>=240000,multi=r['multi'],chord=chord,
                     at_start=elapsed<=120000,valid=valid,kind=musicianship,held=len(held),
                     y=int(len(g)>1),size=len(g),length=0,rank=0,direction=None,
                     motion=None if older is None else mid-older['mid'],mid=mid,
                     renewed=any(m in held for m,x,u in g),changed_bass=False,across=False,
                     source=r['source'],written=r['written'],pulse=r['pulse'],downbeat=r['downbeat'],
                     context=history[-2:].copy())
                if older and older['motion'] is not None:
                    row['direction']=('up' if row['motion']>0 else 'down')if row['motion']*older['motion']<0 else 'continue'
                if not seq and prev and i==prev['position']+1 and valid and prev['valid']:
                    row['changed_bass']=r['bass']!=prev['bass']
                    row['across']=77000<=t-prev['t']<=236000
                row['bass']=r['bass']
                # Earlier contact windows must have closed before they become visible.
                if valid and (not lag or t-lag[0]>=77000):
                    history.append((t,len(g),mid))
                else:history=[]
                prior.extend(g)
                seq.append(row)
            run_length(seq)
            entries.extend(seq)
            prev=seq[-1]if seq else None
    return entries,stat

def summary(rs):
    yes=[r for r in rs if r['y']]
    def dist(group):
        return dict(n=len(group),players=len({r['tag'][1]for r in group}),works=len({r['w']for r in group}),
                    positions=len({(r['w'],r['position'])for r in group}),takes=len({r['tag']for r in group}),
                    spans=len({(r['tag'],r['position'])for r in group}))
    return dict(all=dist(rs),joined=dist(yes),triples=sum(r['size']==3 for r in rs),
            any_held=sum(r['held']>0 for r in rs),join_held=sum(r['held']>0 for r in yes),
            by_interval=Counter(str(int(r['gap']//25000*25)) if r['gap'] else 'initial'for r in yes),
            direction=Counter(r['direction'] or '-'for r in yes))

def inventory(parts,width):
    rows,stat=collect(parts,width)
    assert sum(v['intervals']for v in stat.values())==16122
    result={}
    for split in ('train','4','5'):
        valid=[r for r in rows if r['s']==split and r['valid']]
        primary=[r for r in valid if r['run']]
        subsets={
          'every':valid,'initial':[r for r in valid if r['first']],'late':[r for r in valid if r['late']],
          'moving':[r for r in valid if r['close']],'across':[r for r in valid if r['across']],
          'changed':[r for r in valid if r['across']and r['changed_bass']],
          'primary':primary,'chord':[r for r in primary if r['chord']],
          'quick':[r for r in primary if r['fast']],'long':[r for r in primary if r['length']>=4],
          'quick_long':[r for r in primary if r['fast']and r['length']>=4],
          'quick_late':[r for r in primary if r['fast']and r['late']],
          'prior_turn':[r for r in primary if r['direction']in ('up','down')],
          'long_chord':[r for r in primary if r['length']>=4 and r['chord']]}
        result[split]=dict(intervals=stat[split],**{k:summary(v)for k,v in subsets.items()})
        print('%2d %5s'%(width//1000,split),' '.join('%s %d/%d/%dp'%(k,len(v),sum(r['y']for r in v),len({r['tag'][1]for r in v if r['y']}))for k,v in subsets.items()if k in ('initial','primary','quick','long','quick_long','quick_late','changed')))
    return result

def main():
    parts=read()
    data={str(w//1000):inventory(parts,w)for w in (24000,12000,36000)}
    (D/'inventory.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main()

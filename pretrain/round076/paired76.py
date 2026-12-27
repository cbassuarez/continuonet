"""Counts of printed thirds, bass steps and vocal motion. No calls to the player."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from bisect import bisect_left,bisect_right
import sys,json,re
import numpy as np
D=Path(__file__).resolve().parent;B=D.parent/'round074'
sys.path.insert(0,str(B))
from harvest74 import unpack,load,digest,save
from score74 import NATURAL
def at_letter(letter,sig):
    if type(sig)!=int or abs(sig)>7:return None
    order=(3,0,4,1,5,2,6)if sig>0 else(6,2,5,1,4,0,3)
    return (1 if sig>0 else -1)if letter%7 in order[:abs(sig)]else 0
def natural(d):return NATURAL[d%7]+12*(d//7)
def interpret(mark,entry,sig):
    """A text with more than one possible column cannot identify the attack."""
    base=natural(entry.d+2)
    own=at_letter(entry.d+2,sig)
    if own is None:return None
    mark=mark.replace('-natural','n').replace('sharp','#').replace('flat','b').replace('natural','n')
    match=re.fullmatch(r'([#bn]?)(3|10)?([#bn]?)',mark)
    if not match or not mark:return None
    first,number,last=match.groups()
    if first and last:return None
    sign=first or last
    absolute={'#':1,'b':-1,'n':0,'':own}[sign]
    offset=0 if (own<0 and sign=='#')or(own>0 and sign=='b')else absolute
    return [base+v-entry.m for v in (offset,absolute)]
def figure(events,staff,n,sig):
    values=set();amb=False
    for z in events:
        if z[2]not in (0,staff):continue
        if z[3]=='figure':marks=z[4]
        else:
            if re.search(r'\s',z[4]):amb=True;continue
            marks=[z[4]]
        for pos in marks:
            q=interpret(pos,n,sig)
            if q is not None:values.add(tuple(q))
    if not values:return ('complex'if amb else 'unknown',None)
    if len(values)>1 or amb:return ('complex',None)
    a,b=next(iter(values))
    return ('different' if a!=b else 'major' if a==4 else 'minor' if a==3 else 'outside',[a,b])
def unique(ns,t):
    found=[v for v in ns if v.on<=t<v.off and 'hidden'not in v.flags and 'cue'not in v.flags]
    if len(found)==1:return found[0]
def segment(line,t0,t1):
    if t0<0:return None
    ns=[n for n in line if n.on<t1 and n.off>t0]
    if not ns or ns[0].on>t0 or ns[-1].off<t1:return None
    if any('hidden'in n.flags or 'cue'in n.flags for n in ns):return None
    if any(x.off!=y.on for x,y in zip(ns,ns[1:])):return None
    return sum(t0<n.on<t1 for n in ns)
def size(q,bar):
    return (3 if bar.n>3 and bar.n%3==0 and bar.d==8 else 1)*4*q//bar.d
def examine(k,Q,s,b):
    melody=s.keys
    low=max(n.staff for n in b.keys)
    notes=[n for n in b.keys if n.staff==low]
    tags=defaultdict(list);counts=Counter()
    onsets={n.on for n in notes}
    for z in b.signs:
        counts['all.'+z[3]]+=1
        if z[2]not in(0,low):counts['other staff']+=1
        elif z[0]not in onsets:counts['off attack']+=1
        else:
            counts['aligned.'+z[3]]+=1
            tags[z[0]].append(z)
    final=unique(notes,notes[-1].on)
    if not final or max(n.off for n in notes)!=final.off:return dict(reject='end of bass')
    windows=[];forms=[]
    def relation(n):
        return {0:'home',7:'fifth'}.get((n.m-final.m)%12,'else')
    for i,n in enumerate(notes):
        t=n.on
        if unique(notes,t)is not n:counts['not single']+=1;continue
        v=unique(melody,t)
        bar=b.bars[n.bar]
        source,how=figure(tags.get(t,()),low,n,bar.key)
        counts['sign.'+source]+=1
        color={3:'minor',4:'major'}.get((v.m-n.m)%12,'other')if v else 'unknown'
        if how is not None:
            same=color in ('minor','major')and how[0]==(v.m-n.m)%12
            alt=color in ('minor','major')and how[1]==(v.m-n.m)%12
            if color in ('minor','major'):
                counts['both clear']+=1
                counts['agree']+=int(same);counts['agree absolute']+=int(alt)
            forms.append(dict(bar=bar.label,idx=i,at=[t-bar.at,Q],figure=source,options=how,upper=color,
                              agree=same,absolute=alt))
        if not i:continue
        a=notes[i-1]
        if a.off!=t or unique(notes,t-1)is not a or unique(notes,a.on)is not a:
            counts['break']+=1;continue
        if a.d-n.d!=1 or a.m-n.m!=1:continue
        old=unique(melody,t-1);new=v
        direct=bool(old and new and old.off==new.on==t and new.d-old.d==1 and
                    new.m-old.m==2 and new.m>n.m and (new.m-n.m)%12==0)
        prev=b.bars[a.bar]
        ending=i+1==len(notes)
        rest=not ending and notes[i+1].on>n.off
        breath=bool(ending or rest or 'fermata'in n.flags or new and new.off==n.off and 'fermata'in new.flags)
        latter=relation(n)
        if source in ('major','minor')and color in ('major','minor')and source!=color:combined='conflict'
        elif color in ('major','minor'):combined=color
        elif source in ('major','minor'):combined=source
        else:combined='unknown'
        stable=(prev.n,prev.d)==(bar.n,bar.d)and not(prev.short or bar.short)
        overlap=(not ending and notes[i+1].on<n.off)
        dt=[t-a.on,n.off-t]
        row=dict(index=i,measure=bar.label,at=[t-bar.at,Q],goal=latter,duration=dt,
                 meter=f'{bar.n}/{bar.d}',direct=direct,held=bool(old and old is new),sounded=color,
                 figure=source,third=combined,ending=ending,rest=rest,breakAfter=breath,
                 upper=(new.m-n.m)%12 if new else None,ornament=sorted(set(n.flags)&{'trill-mark','turn','mordent','inverted-mordent'}))
        for key,width in [('quarter',Q),('beat',size(Q,bar))]:
            if stable and not overlap and min(dt)>=width:
                left=segment(melody,t-width,t);right=segment(melody,t,t+width)
                if left is not None and right is not None:row[key]=[left,right]
        windows.append(row)
    return dict(counts=counts,entries=len(notes),relativeEnd=final.bar+1,windows=windows,explicit=forms)
def compare(rows,field,matching):
    results={}
    for k,r in rows.items():
        if r['scope']!='new' or not r['singer']:continue
        groups=defaultdict(lambda:defaultdict(list))
        for w in r.get('windows',[]):
            if field not in w or w['goal']=='else':continue
            cond=(w['meter'],)
            if 'duration'in matching:cond+=tuple(w['duration'])
            if 'rest'in matching:cond+=(w['breakAfter'],)
            groups[cond][w['goal']].append(w[field])
        pairs=[]
        for q in groups.values():
            if 'fifth'in q and 'home'in q:
                pairs.append(np.mean(q['fifth'],axis=0)-np.mean(q['home'],axis=0))
        if pairs:results[k]=np.mean(pairs,axis=0).tolist()
    out=dict(groups=results,works=len(results),composers=len({rows[k]['author']for k in results}))
    if results:
        a=np.array(list(results.values()))
        out.update(mean=a.mean(0).tolist(),signs=[Counter(str(int(np.sign(x)))for x in col)for col in a.T])
        if len(results)>=2:
            index=np.random.default_rng(76001).integers(len(a),size=(20000,len(a)))
            out['interval']=np.quantile(a[index].mean(1),[.025,.975],axis=0).T.tolist()
    return out
def main():
    credits=load(B/'credits.json');raw=load(B/'harvest.json')
    assert all(digest(B/f)==z for f,z in raw['pins'].items()if (B/f).exists())
    pieces={}
    for k,r in raw['checks'].items():
        if r['pool']!='continuo'or 'drop'in r:continue
        Q,(s,b)=unpack(k,r)
        item=examine(k,Q,s,b)
        item.update(author=r['author'],scope=r['scope'],singer=k not in ('5983868','1847861'),quarter=Q)
        pieces[k]=item
    views={}
    for pool in ('new','reserved','instrument'):
        pick={k:r for k,r in pieces.items()if (r['scope']if r['singer']else 'instrument')==pool}
        forms=sum((Counter(r.get('counts',{})) for r in pick.values()),Counter())
        obs=[w for r in pick.values()for w in r.get('windows',[])]
        grouped=defaultdict(Counter)
        for w in obs:
            q=grouped[w['goal']]
            q['n']+=1;q[w['third']]+=1
            for field in ['direct','held','rest','ending','breakAfter','ornament','beat','quarter']:
                q[field]+=int(bool(w.get(field)))
        views[pool]=dict(editions=len(pick),represented=sum(bool(r.get('windows'))for r in pick.values()),
                         authors=Counter(v['author']for v in pick.values()),
                         entries=sum(r.get('entries',0)for r in pick.values()),n=len(obs),goals=grouped,figures=forms)
        print(pool,len(pick),len(obs),dict(grouped['fifth']),flush=True)
    pairs={field+' '+condition:compare(pieces,field,condition)for field in ('quarter','beat')for condition in ('all','duration','duration rest')}
    print({k:v['works']for k,v in pairs.items()})
    report=dict(files={f.name:digest(f)for f in (D/'PLAN.md',Path(__file__),B/'credits.json',B/'harvest.json')},
                sets=views,paired=pairs,readings=pieces)
    save(D/'results.json',report)
if __name__=='__main__':main()

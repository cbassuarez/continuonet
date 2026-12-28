"""Prefer a supported response by the previous complete bar at this pulse."""
from functools import lru_cache
import json
from math import exp,log
from pathlib import Path

@lru_cache(maxsize=1)
def coefficients():
    return json.loads(Path(__file__).with_name('bar169.json').read_bytes())

def heard(kb,tempo,x,w,n):
    """Classify sounding hands, including sustained fingers behind the next key."""
    from r119.dance119 import measure
    from keyaudit import clock
    from keybed import MS
    times=clock(tempo)
    start,stop=times(x),times(x+n*w)
    rows=[(r['onset'],r['off'],r['m'])for r in kb.notes
          if r['hand']=='R'and r['onset']<stop and r['off']>start]
    return [measure(rows,times(t),times(t+w)-times(t),60*MS)
            for t in range(x,x+n*w,w)]

def earlier(p,j,w,n,start=None):
    """Read the issued bar at this phase. No incomplete bars or unnamed physical history."""
    a=(p.a if start is None else start)-3*w
    if a<j*w or j+n>3:return
    return heard(p.kb,p.tempo15,a,w,n)

def adjustment(j,hist,zs,observed):
    """Normalized difference from R119's existing support. Keep the same playback blend."""
    from r119.dance119 import tables
    tab=tables()['3/4'];model=coefficients()
    shift=0.
    for prev,heard in zip(zs,observed,strict=True):
        for k,(task,weight)in enumerate((('contact',.56),('rhythm',.44))):
            row=tab[task][j][hist[k]+1];total=sum(row)
            old=row[heard[k]]/total
            factor=exp(model[task]['3/4'])
            fresh=old*(factor if prev[k]==heard[k]else 1.)/(1+(factor-1)*row[prev[k]]/total)
            shift+=weight*log((.032+fresh)/(.032+old))
        hist=heard;j+=1
    return shift

def propose(p,i,options,count,hist,j,w,sig,stay,f,before,best):
    """Reserve one approved alternative. Only the rehearsal may perform it."""
    if tuple(sig)!=(3,4) or w!=960 or p.b-p.a!=len(before)*w:return best
    from r122 import speak122
    from r034 import commit34
    import grips04
    state=speak122._request.get()
    e=p.env;s=e.sl[i]
    if (not state or i in state['fixed'] or not e.guarded or e.organ or i in p.deny15
          or i in p.level or i in p.meter_mask or i in p.hide_rhythm or not p.depth
          or i in p.forced or p.without_time or p.clock=='off' or p.kb.memory.feel=='straight'
          or getattr(s,'approach',None)or getattr(s,'arrival',None)or getattr(s,'terminal',False)
          or getattr(e,'retained143',None)or getattr(e,'entrance152',None)
          or getattr(e,'space127',None)or hasattr(e,'targets170')
          or (state['keep']is not None and s.event>=state['keep'])):return best
    wanted=getattr(e,'targets169',None)
    if wanted is not None and i not in wanted:return best
    prior=earlier(p,j,w,len(before))
    if not prior:return best
    selected=max(best,key=lambda row:row[0],default=(0.,None,[],None,before,None))
    margin,original,pressed,old_kind,after,_=selected
    if any(a<p.a for m,a,u,t,b in pressed):return best
    original_keys={(m,a,b)for m,a,u,t,b in pressed}
    limits=commit34.promises(p.log)
    reference=adjustment(j,hist,prior,after)
    proposals=[]
    for score,trial,edits,family,off,heard,gain in options:
        if trial is original or heard==after:continue
        if not original_keys.issubset({(m,a,b)for m,a,u,t,b in edits}):continue
        if any(a<p.a or limits.get((a,m),0)>u for m,a,u,t,b in edits):continue
        if len(pressed)==2 and family!=old_kind:continue
        bonus=adjustment(j,hist,prior,heard)-reference
        if bonus<=0:continue
        net=score-log(count[family,off])-stay-1.08+.38*f+.83*bonus
        if net<=margin:continue
        proposals.append((net,trial,edits,family,heard,gain,bonus))
    for net,trial,edits,family,heard,gain,bonus in sorted(proposals,key=lambda x:-x[0]):
        entry=dict(start=p.a,phase=j,original=pressed,edits=edits,previous=prior,before=after,now=heard,
            shift=round(bonus,6),margin=round(net-margin,6))
        if wanted is not None and entry!=wanted[i]:continue
        if not grips04.feasible(p,i,trial):continue
        if wanted is not None:
            p.log[-1]['bar169']=entry
            return [(net,trial,edits,family,heard,gain)]
        if not hasattr(p,'offers169'):p.offers169={}
        p.offers169[i]=entry
        break
    return best

def targets(hand):
    """No action unless the provisionally expected first choice actually survived."""
    out={}
    for i,entry in getattr(hand,'offers169',{}).items():
        row=hand.log[i]
        if row.get('dance119',{}).get('keys',[])!=entry['original']:continue
        if set(row)&{'speaking','flow54','inside107','grip04','mr04','return70'}:continue
        out[i]=entry
    if out:
        i=max(out,key=lambda i:out[i]['margin'])
        return {i:out[i]}

def install(env,spec):
    env.targets169=spec

def preserves(old,new,spec,solved,check):
    """Lifting each new pulse reply back into its first key gives the same hands."""
    a,b=old.right,new.right
    if (a.tempo15!=b.tempo15 or a.env.path!=b.env.path or a.deny15!=b.deny15
            or a.early15!=b.early15 or len(a.log)!=len(b.log)):return False
    for i,item in spec.items():
        t,n=item['start'],len(item['before'])
        if (earlier(a,item['phase'],960,n,t)!=item['previous'] or
                heard(old,a.tempo15,t,960,n)!=item['before'] or
                heard(new,b.tempo15,t,960,n)!=item['now']):return False
        if (b.log[i].get('bar169')!=item or
                b.log[i].get('dance119',{}).get('keys')!=item['edits']):return False
    def view(kb,proof,name):
        fingers={(v['tick'],v['pitch'],v['hand']):v['finger']for v in proof['assignments']}
        rows={}
        for note in kb.notes:
            t,m,h=point=(note['a'],note['m'],note['hand'])
            if point in rows or point not in fingers:return
            finger=fingers[point]
            rows[point]=(note['u'],note['i'],note['kind'],finger,finger)
        if len(rows)!=len(fingers):return
        for i,item in spec.items():
            for m,start,lift,stroke,end in item[name]:
                key=(start,m,'R');reply=(stroke,m,'R')
                if key not in rows or reply not in rows:return
                u,j,kind,first,_=rows[key];z,k,action,_,last=rows.pop(reply)
                if (j!=i or k!=i or u!=lift or not start<lift<stroke<z or
                    action!='response119' or kind not in ('place','spread')):return
                rows[key]=(z,i,kind,first,last)
        return rows
    expected=view(old,solved,'original')
    return expected is not None and expected==view(new,check,'edits')

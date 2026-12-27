"""Find audible long-range pairs. The search is exploratory and every seed is counted."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from cues70 import *
TRIALS=[(8,7318024,0,'rise'),(8,7318006,1,'rise'),(8,7318028,3,'alternate'),(16,7326003,4,'alternate'),(16,7326005,0,'alternate')]
def play(n,seed,cue,mode):
    q=plan(n,seed)
    p,q=[capture(cfg)for cfg in (q,dict(q,stroke=dict(event=cue,mode=mode)))]
    a,b=[t['hand']['body']['physical']for t in (p,q)]
    i=p['slots'][cue];x=start(i);y=x+round(i['d']*960)
    def outside(s):return [r for r in s['rows']if r['track']!=2 or not x<=r['tick']<y]
    assert outside(a)==outside(b)and a['rows']!=b['rows']and a['tempo']==b['tempo']
    return p,q
def receiver(p,seed,passes=1):
    return dict(base(bars(A,B),passes,seed),continuation={'after':p['hand']})
def segment(p,a,b):return [k for k in pan.keys(p['rows'])if a<=k[0]<b and k[3]==2]
def run(idx,count,offset):
    n,seed,cue,mode=TRIALS[idx]
    a,b=play(n,seed,cue,mode)
    res=[];totals=Counter()
    for j in range(count):
        key=7330000+idx*10000+offset+j
        r=capture(receiver(a,key))
        totals['calls']+=1
        totals['failed']+=bool(r.get('error'))
        u=hits(r).get(cue)
        if u:
            totals['hit']+=1
            s=capture(receiver(b,key))
            v=hits(s).get(cue)
            if not v or u['input'][:20]!=v['input'][:20] or u['input'][-3]==v['input'][-3]:
                totals['unmatched']+=1
            else:
                totals['both']+=1
                assert u['events']==v['events']==n and u['at']==v['at']and u['external']and v['external']
                t=u['at'];end=t+round(r['slots'][cue]['d']*960)
                change=segment(r,t,end)!=segment(s,t,end)
                stable=segment(r,0,t)==segment(s,0,t)and r['slots']==s['slots']
                if change:totals['heard']+=1
                if change and stable:
                    d=delta(r,s)
                    labels=[k['info'][cue].get('subdivision')for k in (r,s)]
                    result=dict(key=key,labels=labels,delta=[u['delta'],v['delta']],lag=n,cue=cue,source=seed,
                        lengths=[len(segment(p,t,end))for p in (r,s)],
                        lost=[k for k in ('bass','left','lost_motion','registration','lost_prior','lost_support')if d[k]],
                        issues=[r['issues'],s['issues']],before=r['raw'],after=s['raw'])
                    print('example',idx,key,labels,result['lengths'],result['lost'],flush=True)
                    res.append(result)
        if totals['calls']%16==0:print(idx,totals,flush=True)
    path=L/f'search-{idx}-{offset}.json'
    path.write_text(json.dumps(dict(trial=TRIALS[idx],count=count,offset=offset,totals=totals,pairs=res),indent=1)+'\n')
if __name__=='__main__':
    earlier.init('070')
    run(*map(int,sys.argv[1:]))

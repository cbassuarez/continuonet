"""Search development seeds for isolated committed pulse decisions at an old bass."""
import sys,json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import batch71 as run
from batch71 import OUT,TRIALS,play,receiver,earlier,pan,capture,hits,pulse,segment,evidence,delta,spec,base,bars,A,B

from proof71 import pulse,evidence
TRIALS=[*TRIALS,(8,7318002,0,'alternate'),(8,7318004,1,'alternate'),(16,7326020,1,'alternate')]
def compare(r,s,cue,a,b):
    if 'error'in s:return 'refusal'
    u,v=[hits(x).get(cue)for x in (r,s)]
    if (not u or not v or u['input'][:20]!=v['input'][:20]or u['input'][-3]==v['input'][-3]):return 'different history'
    if evidence(r,cue,u,a)or evidence(s,cue,v,b):return 'inaccurate'
    if r['raw']==s['raw']:return 'same'
    if u['at']!=v['at'] or r['slots']!=s['slots']:return 'voicing'
    t=u['at']
    if segment(r,0,t)!=segment(s,0,t):return 'earlier'
    p,q=[pulse(pan.keys(x['rows']),t)for x in (r,s)]
    if p[1]!=0 or q[1]!=1:return 'no target'
    if any(x.get('issues')for x in (r,s)):return 'issues'
    d=delta(r,s)
    for k in ('tempo','bass','left','registration','lost_motion','lost_prior','lost_support'):
        if d[k]:return k
    if [n for n in r['rows']if n['track']!=2 or n['tick']<t]!=[n for n in s['rows']if n['track']!=2 or n['tick']<t]:
        return 'fingers'
    if any(r['trace'].get(k)!=s['trace'].get(k)for k in ('ending','link','roll')):return 'delivery'
    lo,hi=[segment(x,t,t+960)for x in (r,s)]
    return dict(lag=u['events'],time=t/960,upper=[lo,hi],deltas=[u['delta'],v['delta']],
        rows=[x['raw']for x in (r,s)],choices=[x['choice'][cue]for x in (r,s)],
        status=[(x.get('response')or{}).get('status')for x in (r,s)])
def check(idx,num,offset):
    n,seed,cue,mode=TRIALS[idx]
    a,b=play(n,seed,cue,mode)
    counts=Counter();result=[];denied=Counter()
    for i in range(num):
        k=7330000+idx*10000+offset+i
        r=capture(receiver(a,k))
        counts['calls']+=1
        m=hits(r).get(cue)
        if not m:
            counts['refused']+=int('error'in r)
        else:
            counts['matched']+=1
            s=capture(receiver(b,k))
            for x in [r,s]:
                req=x.get('response')
                if req:denied[req.get('reason',req['status'])[:65]]+=1
            out=compare(r,s,cue,a,b)
            if type(out)is str:counts[out]+=1
            else:
                assert out['lag']==n
                print('pair',k,n,cue,out['choices'],out['status'],flush=True)
                result.append(dict(seed=k,**out));counts['pairs']+=1
        if counts['calls']%24==0:print(idx,counts,denied,flush=True)
    report=dict(version=spec('071')['checkpoint'],config=TRIALS[idx],offset=offset,count=num,counts=counts,reasons=denied,examples=result)
    (OUT/f'pairs-{idx}-{offset}.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':
    earlier.init('071')
    check(*map(int,sys.argv[1:]))

"""Measure note changes, unbroken ties, the real clock, settling and every prior obligation."""
import json,sys
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import pan,earlier,keys,spec,jobs,get,delta,coverage
import later68,contrast68,transfer68
from motion.audit import start,clock

def measure(a,b):
    end=b['trace'].get('ending')
    s=b['slots'][-1]
    at=start(s);ms=clock(b)
    prior,now=[pan.keys(r['rows'])for r in (a,b)]
    def prefix(ns):
        return sorted((t,u,m,h)for t,u,m,h in ns if h!=2 or t<at)
    def fingers(r):
        return [n for n in r['rows']if n['track']!=2 or n['tick']<at]
    def tail(ns):return sorted((t,u,m)for t,u,m,h in ns if t>=at and h==2)
    old,new=tail(prior),tail(now)
    fixed=sorted((t,m,u,h)for t,u,m,h in now if h!=2 and t>=at)
    fields=dict(sameApproach=prefix(prior)==prefix(now),sameFingers=fingers(a)==fingers(b),
                sameVoicing=a['slots']==b['slots'],sameClock=a['tempo']==b['tempo'],
                sameLeft=[v for v in prior if v[-1]!=2]==[v for v in now if v[-1]!=2],
                prior=old,after=new,start=at,lower=fixed,ring=None)
    if not end:return fields
    info=b['lines'][-1]['ending54']
    assert info['mode']==end['mode'] and end['slot']==len(b['slots'])-1
    t=info['times'][-1]
    sounding={m:u for a0,u,m,h in now if a0<=t<u and (h==0 or (h==2 and m in s['voicing']))}
    assert all(m in sounding for m in [s['b'],*s['voicing']])
    together=ms(t,min(sounding.values()))
    assert together>=150 and abs(together-end['ring_ms'])<1.e-5
    assert abs(ms(at,t)-end['settle_ms'])<1.e-5
    actual={(a0,m)for a0,b0,m in new}
    expected=set(zip(info['times'],info['pitches'],strict=True))
    assert expected<=actual
    if end['mode']=='spread':
        assert actual==expected
        keep=set(info['locked'])
        assert all((t0,m)in actual for t0,u,m in info['original']if m in keep)
        same=sorted((m,u)for a0,u,m in old)==sorted((m,u)for a0,u,m in new)
        same=same and all((t0,m)in actual for t0,u,m in old if m in keep or t0==at)
    else:
        keep=set()
        # When a request was previously reduced to a neighbor, compare
        # the arrivals themselves, then classify the enrichment separately.
        earlier=a['lines'][-1].get('ending54')
        limit=earlier['times'][0]if earlier and earlier['mode']!='spread'else 1<<62
        before=sorted((t0,m)for t0,u,m in old if t0<limit)
        same=before==sorted((t0,m)for t0,u,m in new if t0<info['times'][0])
        same=same and info['times'][0]>at
    return dict(fields,mode=end['mode'],settle=round(ms(at,t),3),ring=round(together,3),
                locked=sorted(keep),arrival=same,carried=[m for t0,u,m,h in now if h==2 and t0<at<u])

def run(k):
    extra=k in ('contrast','later',*transfer68.T)
    data=transfer68.Panel(k)if k in transfer68.T else contrast68 if k=='contrast'else later68 if k=='later'else sys.modules['capture68']
    configs=list(data.jobs()if extra else ((i,arm,cfg,None)for i,arm,cfg in jobs(k)))
    def load(v):return data.get(v)if extra else data.get(v,k)
    pre=load('067');post=load('068')
    summary=Counter();rejects=[];warning=[];effects=[];distribution=Counter()
    for (i,arm,cfg,context),a,b in zip(configs,pre,post,strict=True):
        name=str(i)+'-'+arm
        def fail(rule,*extra):rejects.append([name,rule,*extra])
        assert (i,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        summary['calls']+=1
        if 'error'in a or 'error'in b:
            if a!=b:fail('changed refusal',a.get('reason'),b.get('reason'))
            else:summary['matchedRefusal']+=1
            continue
        if a['issues']or b['issues']:
            warning.append([name,a['issues'],b['issues']])
            if a['issues']!=b['issues']:fail('warning')
        if a['bass']!=b['bass']or a['registration']!=b['registration']:fail('score')
        old,new=a['trace'],b['trace']
        if old.get('wanted_end')!=new.get('wanted_end')or old.get('wanted_roll')!=new.get('wanted_roll'):fail('proposal')
        want=old.get('wanted_end')or'plain'
        def heard(trace):return (trace.get('ending')or{}).get('mode','plain')
        h0,h1=map(heard,(old,new))
        if context:
            key=[context['figure'],context['third'],str(context['roll'])]
            if (context['label']!=want or context['roll']!=bool(old.get('wanted_roll'))):summary['ineligible']+=1
        else:key=['seventh' if a['support']else 'other']
        distribution['|'.join(key+[want,h0,h1])]+=1
        diff=a['raw']!=b['raw']
        for field in ['roll','link','ending']:
            summary['old_'+field]+=bool(old.get(field))
            summary[field]+=bool(new.get(field))
            if old.get(field)and old[field]!=new.get(field):
                if field=='ending' and h0=='neighbor' and h1==want and want in ('combined','flourish'):
                    summary['fullRequest']+=1
                else:fail('altered '+field)
        if 'rows'in b:coverage(b)
        if not diff:continue
        summary['changed']+=1
        if 'rows'not in a or 'rows'not in b:fail('outside panel');continue
        z=delta(a,b)
        for item in ('bass','registration','left','lost_motion','lost_prior','lost_support','tempo'):
            if z[item]:fail(item)
        m=measure(a,b)
        if h1=='plain'or (h0!='plain'and not(h0=='neighbor'and h1==want and want in ('combined','flourish'))):
            fail('replacement',h0,h1)
        if h1!='plain':
            s=b['slots'][-1];info=b['lines'][-1]['ending54'];pin=info.get('tie68')
            if not pin:
                fail('not projected')
            else:
                from r068 import tie68
                ns=pan.keys(b['rows'])
                ms=clock(b);at=start(s)
                tie68.verify(s,info,ns,ms)
                hold,=[(t,u,m)for t,u,m,h in ns if h==2 and t<at<u]
                original=[(t,u,m)for t,u,m,h in pan.keys(a['rows'])if h==2 and t<at<u]
                if original!=[hold]:fail('changed hold')
                t=info['times'];seq=info['pitches']
                gaps=[round(ms(j,k),4)for j,k in zip(t,t[1:])]
                m.update(steady=hold,moving=pin['moving'],principal=info['principal'],
                         inner=info['principal']!=s['voicing'][-1],gaps=gaps,pitches=seq)
                summary['inside']+=m['inner']
                summary['tie']+=1
        for field in ('sameApproach','sameFingers','sameVoicing','sameClock','sameLeft','arrival'):
            if not m.get(field):fail(field)
        effects.append(dict(name=name,before=a['raw'],midi=b['raw'],roll=bool(new.get('roll')),
                            context=context,want=want,old=h0,heard=h1,support=b['support'],**m))
    result=dict(panel=k,parent=spec('067')['after_sha256'],archive=spec('068')['after_sha256'],
        summary=summary,problems=rejects,warnings=warning,distribution=distribution,effects=effects)
    (D/(k+'.json')).write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print(k,summary,len(rejects),rejects[:4],flush=True)
if __name__=='__main__':
    earlier.init('068')
    for k in sys.argv[1:]or (*keys,'contrast','later',*transfer68.T):run(k)

"""Independently reconstruct the decision from pressed and released keys."""
from pathlib import Path
from collections import Counter
import sys,math,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch71 import jobs,spec,hits,read,pan,delta,movement
from proof71 import evidence,pulse
from transfer71 import GROUPS,cases
PILOT=('eight','sixteen','shift','other')
RECENT=json.loads((HERE.parent/'recent71.json').read_bytes())
MATCH=json.loads((HERE.parents[1]/'round070/phrase70.json').read_bytes())
WINDOWS={'early':(180,90),'wide':(300,30),'ungrouped':(-1,0)}
def sigmoid(z):return 1/(1+math.exp(-z))
def score(x,model):
    return model['scale']*sum(a*b for a,b in zip(x,model['weights'],strict=True))
def recompute(x,y,rank):
    z=score(x[:20],RECENT)
    p=sigmoid(z)
    q=sigmoid(z+score(x,MATCH))
    up=max(0,q-p)/(1-p)
    down=max(0,p-q)/p
    assert abs(p*(1-down)+(1-p)*up-q)<1e-14
    goal=int(rank<1-down)if y else int(rank<up)
    return p,q,goal
def point(case,i,site,row,tally):
    t=site['at'];anchor=site['reference']
    notes=pan.keys(row['rows'])
    event=row['slots'][i]['event']
    rank=float(np.random.default_rng([case['seed'],event,71037]).random())
    marks=evidence(row,i,site)
    assert not marks,(case['seed'],i,marks)
    y=site['activity'][1]
    p,q,goal=recompute(site['input'],y,rank)
    assert (site['recent'],site['matched'],site['rank'],site['goal'])==(p,q,rank,goal)
    tally['motion']+=y
    tally['cue']+=site['input'][-3]
    tally['samePitch']+=site['input'][7]
    tally['signedChange']+=goal!=y
    for mode,(limit,share) in WINDOWS.items():
        pulses=[pulse(notes,a,limit,share)for a in (t-2880,t-1920,t-960,anchor,t)]
        x=site['input'][:8]+sum(pulses[:-1],[])
        z=pulses[-1][1]
        _,_,wish=recompute(x,z,rank)
        tally[mode+'Cue']+=x[-3]!=site['input'][-3]
        tally[mode+'Input']+=x!=site['input']
        tally[mode+'Class']+=y!=z
        tally[mode+'Choice']+=wish!=goal
def kept(r,t):
    return sorted((v['tick'],v['end'],v['pitch'],v['track'],v['finger'])for v in r['rows']if v['track']!=2 or v['tick']<t)
def diff(a,b,i,v):
    t=v['at'];d=delta(a,b)
    assert d['midi'] and d['hands'] and all(not v for k,v in d.items()if k not in ('midi','hands')),d
    assert movement(a,b)>=t and kept(a,t)==kept(b,t)
    assert a['slots']==b['slots'] and a['issues']==b['issues']
    for k in ('ending','roll','link','status','wanted_roll','wanted_end'):
        assert a['trace'].get(k)==b['trace'].get(k)
    assert not evidence(a,i,v)
    def extract(r):
        return [(x-t,m)for x,u,m,h in pan.keys(r['rows'])if h==2 and t<=x<t+960]
    p,q=map(extract,(a,b))
    u=hits(b)[i]
    assert u['input']==v['input'] and u['activity'][1]!=v['activity'][1]
    assert u['activity'][1]==v['goal']==v['input'][-3] and p!=q
    return dict(at=t,lag=v['events'],fromTick=v['reference'],goal=v['goal'],old=p,new=q,
                probabilities=[v['recent'],v['matched']],before=a['raw'],after=b['raw'],
                first=movement(a,b),protected=len(kept(a,t)))
def panel(name):
    inputs=jobs if name in PILOT else cases
    count,tests,refusal=Counter(),Counter(),Counter()
    changed=[];issues=[];errors=[];chosen=None
    for (tag,cfg),a,b in zip(inputs(name),read('069',name,inputs),read('071',name,inputs),strict=True):
        count['calls']+=1
        if a.get('error')or b.get('error'):
            assert a.get('error')==b.get('error') and a.get('reason')==b.get('reason')
            errors.append([tag,a['reason']]);count['failures']+=1
            continue
        if not chosen:chosen=tag
        if b['issues']:issues.append([tag,b['issues']])
        assert a['issues']==b['issues']
        v=b.get('response')
        sites=hits(b)
        count['scores']+=bool(sites);count['sites']+=len(sites)
        if name in ('near','compound'):assert not sites
        for i,site in sites.items():
            # The post-decision ledger describes the sounded result.
            point(cfg,i,site,b,tests)
        if v:
            count['tried']+=1
            assert v['source']==a['raw'] and v['site']['activity']==v['before']
            point(cfg,v['slot'],v['site'],a,Counter())
            if v['status']=='played':
                assert v['after']==sites[v['slot']]['activity'] and v['goal']==v['after'][1]
                change=diff(a,b,v['slot'],v['site'])
                count['changed']+=1
                count['add' if v['goal'] else 'withdraw']+=1
                changed.append(dict(seed=tag,**change))
            else:
                assert v['status']=='declined'
                refusal[v['reason']]+=1
        if not v or v['status']!='played':
            assert a['raw']==b['raw'] and a['rows']==b['rows']
    print(name,dict(count),dict(refusal),len(issues),flush=True)
    return dict(counts=count,recorded=tests,declined=refusal,changed=changed,issues=issues,errors=errors,
                example=changed[0]['seed']if changed else chosen)
def combine(records):
    return {key:dict(sum((Counter(v[key])for v in records.values()),Counter()))for key in ('counts','recorded','declined')}
def result(groups):
    rows={name:panel(name)for name in groups}
    report=dict(reader=spec('071')['checkpoint'],earlier=spec('069')['checkpoint'],results=rows,total=combine(rows))
    filename='pilot' if groups==PILOT else 'transfer' if groups==GROUPS else None
    if filename:
        (HERE/(filename+'.json')).write_text(json.dumps(report,indent=1)+'\n')
        print(filename,report['total'])
if __name__=='__main__':
    result(PILOT if sys.argv[1]=='pilot' else GROUPS if sys.argv[1]=='test' else tuple(sys.argv[1:]))

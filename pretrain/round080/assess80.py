"""Independent performance audit at every site. Keep partial and full repairs separate."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel80 import read,path,PRE,pan,probes
ARMS=('controls','312','stop','internal','repeat')
def summary(x):
    return Counter(listened=1,wrong=x['wrong'],third=x['early'],octave=bool(x['hits']),step=bool(x['directed']),
                   bass=x['attacked'],joint=x['maxJoint']>=min(.2*x['duration'],80)-.001)
def summarize(r):
    slots=Counter()
    for x in r.get('targets',()):slots.update(summary(x))
    return slots
def sort_earlier(p,cut):
    return sorted((row for row in p['hands']if row['tick']<cut or row['track']!=2),
                  key=lambda n:(n['track'],n['tick'],n['pitch']))
def compare(ver,arm):
    totals=Counter();before=Counter();after=Counter();reasons=Counter();interesting=[];parts=defaultdict(Counter)
    first,now=read('079',arm),read(ver,arm)
    assert len(first)==len(now)==dict(controls=96,stop=192,internal=96,repeat=96,**{'312':10})[arm]
    for x,y in zip(first,now,strict=True):
        a,b=x['result'],y['result']
        assert dict(x,result=b)==y
        name=x['name'];seed=x['seed']
        totals['calls']+=1
        before.update(summarize(a));after.update(summarize(b))
        if 'refusal'in a:
            totals['originalRefusals']+=1
            totals['recovered']+=int('refusal'not in b)
            if 'refusal'not in b:interesting.append(dict(seed=seed,name=name,degree=x['degree'],recovered=True))
        if 'refusal'in b:
            totals['refused']+=1;totals['lost']+=int('refusal'not in a);continue
        for t in b['targets']:
            if arm=='312':parts['accented'if t['hemiola']else 'other'].update(summary(t))
            elif arm=='controls':parts[name].update(summary(t))
            else:parts[str(t['i'])].update(summary(t))
        if 'refusal'in a:continue
        same=a['midi']==b['midi']
        totals['same']+=int(same)
        assert all(a[k]==b[k]for k in ('score','hemi','motions'))
        q=b['repair']or {}
        if name=='octave':assert all(t['forced']and t['hits']for t in b['targets'])
        if arm=='controls':assert same and a['hands']==b['hands'] and not q
        if not any(t['hits']and not t['forced']for t in a['targets']):
            totals['cleanBefore']+=1
            totals['changedClean']+=int(not same)
        if same:assert a['hands']==b['hands']
        else:
            totals['changed']+=1
            plan=q.get('plan','unexplained')
            totals[plan]+=1
            if q.get('targets'):
                onset=min(r['start']for r in q['targets'])
                totals['earlierChanges']+=int(sort_earlier(a,onset)!=sort_earlier(b,onset))
            totals['tempoChanges']+=int(a['clock']!=b['clock'])
            totals['leftChanges']+=int(sort_earlier(a,0)!=sort_earlier(b,0))
        faults=[]
        for aa,bb in zip(a['targets'],b['targets'],strict=True):
            if aa['hits'] and not bb['hits']:totals['freed']+=1
            if not aa['hits'] and bb['hits']:totals['intrusions']+=1
            if aa['early'] and not bb['early']:totals['lostThird']+=1
            if aa['directed'] and aa['directed']!=bb['directed']:totals['stepChanges']+=1
            if aa['directed'] and not bb['directed']:totals['lostStep']+=1
            if summary(aa)['joint'] and not summary(bb)['joint']:totals['lostJoint']+=1
            if arm!='controls'and (bb['hits']or not bb['early']or not bb['directed']):
                faults.append(dict(slot=bb['i'],doubling=bb['hits'],step=bb['directed'],third=bb['early']))
        if faults:
            errors=[r.split("'reason': ")[-1].split("'}")[0] for r in q.get('declines',[])]
            reasons.update(errors)
            interesting.append(dict(seed=seed,name=name,degree=x['degree'],remaining=faults,declines=errors))
    return dict(reference=pan.sha(path('079',arm).read_bytes()),candidate=pan.sha(path(ver,arm).read_bytes()),
                outcomes=totals,before=before,after=after,parts=parts,reasons=reasons,examples=interesting)
def inspect(v):return {a:compare(v,a)for a in ARMS}
if __name__=='__main__':
    v=sys.argv[1]
    data=inspect(v)
    for k,r in data.items():
        print(k,dict(r['outcomes']),dict(r['after']))
        print(r['reasons'].most_common(5))
    (PRE/('round'+v)/'panel80.json').write_text(json.dumps(data,indent=1)+'\n')

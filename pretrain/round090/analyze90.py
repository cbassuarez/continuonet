"""Pair the frozen requests before aggregating over occurrences or keys."""
from pathlib import Path
import sys,json,statistics
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture90 import check,get,hashfile,output,D,PRE,pan
from evidence90 import carry,contact
from sound83 import adversarial

def stats(values):
    x=sorted(values)
    return [min(x),statistics.median(x),max(x)]if x else None

def label(j):return str(j['id'])+(j['degree']or'-')
def hand(p,J):
    rows=carry(p,J)
    count=Counter(jobs=1)
    for z in rows:
        for region in ('all',z['where'],z['phase']):
            count[region+'.over']+=1
            count[region+'.returns']+=bool(z['back'])
            count[region+'.keys']+=len(z['back'])
        count['crossingChange']+=bool(z['changes']and z['back'])
        count['planned']+='planned'in z
        count['retimed']+=z.get('retimed',False)
    count['withReturn']+=any(t['back']for t in rows)
    count['withPlan']+=any('planned'in t for t in rows)
    count['withdrawn']+=sum(bool(s.get('withdrawn88'))for s in p['segments'])
    return rows,count

def describe(v,requests,rows):
    cadence=defaultdict(Counter);hands=defaultdict(Counter)
    events=[];declines=[];proposals=[];failure=[];joint=[]
    for j,p in zip(requests,rows,strict=True):
        if 'declined'in p:
            declines.append([label(j),p['declined']])
            continue
        held,ct=hand(p,j)
        for group in ('all',j['arm'],j['degree']or'control'):hands[group].update(ct)
        if j['degree']is None:assert not p['repair']and not p['sites']
        for z in held:
            events+=z['back']
            if 'planned'in z:proposals.append(dict(request=label(j),**z))
        for t in p['sites']:
            r,e=contact(t,p);joint.append(t['maxJoint'])
            for group in ['all',j['degree'],j['cfg']['key'],j['cfg']['meter'],j['cfg']['style'],
                        'repeat'if j['cfg']['passes']>1 else 'single']:
                cadence[group].update(r)
            if not r['full']or not r['snapshot']:
                failure.append(dict(request=label(j),key=j['cfg']['key'],slot=t['i'],
                      doubled=t['hits'],step=t['directed'],support=t['maxJoint'],heard=e))
    return dict(archive=json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256'],
        source=hashfile(output(v)),jobs=len(rows),refusals=declines,cadence=cadence,
        support=stats(joint),hands=hands,gap=stats(q['gapMs']for q in events),
        attacks=stats(q['attackMs']for q in events),exceptions=failure,planned=proposals)

def earlier(p,t):
    cut=t['onset']
    rows=[r for r in p['hands']if r['tick']<cut]
    starts=sorted((v['tick'],v['pitch'],v['track'])for v in rows)
    fingers=sorted((v['tick'],v['pitch'],v['track'],v['finger'],v['hand'])for v in rows)
    prefix=sorted((v['tick'],v['pitch'],v['track'],min(v['end'],cut))for v in rows)
    durations=sorted((v['tick'],v['pitch'],v['track'],v['end'])for v in rows)
    return dict(starts=starts,prefix=prefix,fingers=fingers,through=durations)

def comparison(requests,old,now):
    job=defaultdict(Counter);site=defaultdict(Counter)
    pairs=defaultdict(dict);exception=[];returns=[];earlierEdits=[]
    for j,p,q in zip(requests,old,now,strict=True):
        J=label(j);a=Counter(jobs=1)
        if 'declined'in p or 'declined'in q:
            a.update(dict(oldDeclined='declined'in p,newDeclined='declined'in q))
        else:
            assert p['score']==q['score']
            lower=lambda z:[r for r in z['hands']if r['track']!=2]
            carried=lambda z:{(r['at'],r['pitch'])for r in carry(z,j)if r['back']}
            oldHeld,newHeld=carried(p),carried(q)
            added=sorted(newHeld-oldHeld);lost=sorted(oldHeld-newHeld)
            if added or lost:returns.append(dict(request=J,added=added,lost=lost))
            a.update(dict(changed=p['midi']!=q['midi'],tempo=p['clock']!=q['clock'],lower=lower(p)!=lower(q),
                addedReturns=len(added),lostReturns=len(lost),motion=p['motion']!=q['motion'],
                changedWithoutNewCarry=p['midi']!=q['midi']and not added))
            for t,s in zip(p['sites'],q['sites'],strict=True):
                assert all(t[k]==s[k]for k in ('i','onset','join','end','degree','prior','root'))
                x,y=contact(t,p)[0],contact(s,q)[0]
                z=Counter(sites=1)
                for k in ('octave','step','support','snapshot','heard','full','before.moving',
                           'after.moving','before.delayedPair','after.delayedPair'):
                    z[k+'.gain']+=x[k]<y[k]
                    z[k+'.loss']+=x[k]>y[k]
                before,after=earlier(p,t),earlier(q,s)
                flags={k:before[k]!=after[k] for k in before}
                for k,changed in flags.items():z['prior.'+k]+=changed
                if flags['prefix']or flags['fingers']:earlierEdits.append(dict(request=J,slot=t['i'],**flags))
                for arm in ('all',j['degree'],j['cfg']['key'],'repeat' if j['cfg']['passes']>1 else 'single'):
                    site[arm].update(z)
                pairs[(j['id'],t['i'])][j['degree']]=int(y['full'])-int(x['full'])
                if z['octave.gain']or any(z[k+'.loss']for k in (
                        'step','support','heard','full','before.moving','after.moving')):
                    exception.append(dict(request=J,slot=t['i'],summary={k:v for k,v in z.items()if v}))
        for arm in ('all',j['arm'],j['degree']or'control'):job[arm].update(a)
    paired=Counter()
    for k,p in pairs.items():
        if set(p)!=set(('V','v')):paired['unpaired']+=1
        else:paired[str(p['V'])+','+str(p['v'])]+=1
    return dict(jobs=job,sites=site,paired=paired,earlierEdits=earlierEdits,losses=exception,returns=returns)

def audit(versions=('079','085','089')):
    requests=check();adversarial()
    records={v:get(v)for v in versions}
    summary={v:describe(v,requests,r)for v,r in records.items()}
    contrasts={i+'-'+v:comparison(requests,records[i],records[v])for n,v in enumerate(versions)for i in versions[:n]}
    return dict(inputs=hashfile(D/'inputs.json'),files={p:hashfile(D/p)for p in
       ('capture90.py','analyze90.py','evidence90.py')},versions=summary,contrasts=contrasts)

if __name__=='__main__':
    data=audit()
    for v,r in data['versions'].items():
        print(v,len(r['refusals']),r['cadence']['all']['full'],r['gap'],r['attacks'])
    for k,r in data['contrasts'].items():
        print(k,r['paired'],r['jobs']['all'])
    (D/'results.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')

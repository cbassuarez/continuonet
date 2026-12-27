"""Verify a delivered line against MIDI, a separately implemented predictor and its history."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np
import math,sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture64 import jobs,get,spec,earlier,pan
from describe64 import summaries,cells
from compare import timing,delta,coverage

@lru_cache(1)
def weights():
    m=json.loads((D.parent/'line/line64.json').read_bytes())
    assert m['max']==8
    return {k:np.array(v['q'])*v['scale']for k,v in m['params'].items()}
@lru_cache(2048)
def score(x):
    w=weights()
    state=np.zeros(16)
    for i,di in enumerate(x):
        d=di*(1 if x[-1]>0 else -1)
        n=abs(d)
        last=x[i-1]if i else 0
        m=di*last
        a=[d/9.,1 if d>0 else -1,n/9.,n<=2,3<=n<=4,5<=n<=7,n>=8,
             m>0,m<0 and di==-last,m<0 and di!=-last,abs(last)==n,abs(last+di)/18.]
        state=np.tanh(w['b']+w['U'].T@state+w['W'].T@np.array(a,dtype=float))
    out=w['V'].T@state+w['a']
    v=np.exp(out-max(out))
    return tuple(v/v.sum())

def play(step,picks,target,u):
    z=sum(picks)*u
    k=np.searchsorted(np.cumsum(picks),z,side='left')
    return step[min(k,len(step)-1)]
def verify(b,cfg):
    from r064 import guide64
    from r062 import law62
    stats=Counter()
    old=[]
    counts=[]
    series=[]
    for s,f in cells(b):
        line=f['guide64']
        seq=f['pitches']
        assert f['tail64']==(old+seq)[-17:] and set(seq)==set(line)
        assert seq[:3]==line[:3] and seq[-3:]==line[-3:]
        keep=guide64.reservations(f['times'],f['extra62'])
        args=(line,old,cfg['seed'],s['event'],f['mode'],bool(f['outgoing']),keep,f['route64']or 0)
        trace=[]
        candidate=guide64.propose(*args,trace=trace)
        assert seq==line or seq==candidate
        ns=[(t,u,m,'R','',True)for t,u,m,h in pan.keys(b['rows'])if h==2 and t in f['times']]
        start=round(960*s['t']);end=round(960*(s['t']+s['d']))
        assert guide64.voices(ns,s['voicing'],start,end)==f['parts64']
        if f['mode']!='wave':
            assert seq==line and not trace
            old=(old+seq)[-17:]
            continue
        stats['cells']+=1
        stats['planned']+=len(seq)
        stats['moved']+=int(seq!=line)
        stats['different']+=sum(a!=b for a,b in zip(seq,line,strict=True))
        stats.update('limit_'+v for v in f['limits64'])
        if f['route64'] is None:
            assert seq==line
            stats['fixed']+=1
        else:
            assert guide64.propose(*args,prediction=score)==seq
            trimmed=guide64.propose(*args,prediction=lambda x:score(x[-2:]))
            flat=guide64.propose(*args,prediction=lambda x:(1/3,)*3)
            reset=guide64.propose(line,[],*args[2:])
            stats['shortCells']+=seq!=trimmed
            stats['flatCells']+=seq!=flat
            stats['fromPrevious']+=seq!=reset
            stats['changesAfterCut']+=sum(x!=y for x,y in zip(seq,reset,strict=True))
            for history,moves,aim,u,p,w,answer in trace:
                expected=score(history)
                assert max(abs(x-y)for x,y in zip(p,expected,strict=True))<1.e-12
                assert play(moves,w,aim,u)==answer
                stats['predicted']+=1
                stats['long']+=len(history)==8
                # Each option has a physical prior. Hold it fixed while
                # removing only the older observations or the learned rule.
                # Reconstruct the last pitch from each option's direction by
                # replaying the same passage in a separate call below.
            def decisions(model):
                seen=[]
                def choice(past,options,aim,chance,predict,output):
                    x=guide64.context(past)
                    a=original(past,options,aim,chance,predict,output)
                    if len(x)>=2 and len(options)>1:
                        b=original(past,options,aim,chance,model,None)
                        seen.append(int(a!=b))
                    return a
                from unittest.mock import patch
                original=guide64.choose
                with patch.object(guide64,'choose',choice):
                    assert guide64.propose(*args)==seq
                assert len(seen)==len(trace)
                return sum(seen)
            stats['directShort']+=decisions(lambda x:score(x[-2:]))
            stats['directFlat']+=decisions(lambda x:(1/3,)*3)
        old=(old+seq)[-17:]
    return stats

def compare(k):
    earlier.init('064')
    before=get('063',k)
    after=get('064',k)
    totals=Counter();changes=Counter();stats=Counter()
    problems=[];warnings=[];details=[]
    pairs=[]
    for (i,arm,cfg),a,b in zip(jobs(k),before,after,strict=True):
        assert (i,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        name=str(i)+'-'+arm
        totals['calls']+=1
        def note(what,*detail):problems.append([name,what,*detail])
        if 'error'in a or 'error'in b:
            note('refusal',a.get('reason'),b.get('reason'));continue
        if a['issues'] or b['issues']:
            warnings.append([name,a['issues'],b['issues']])
            if b['issues']and b['issues']!=a['issues']:note('new warning',b['issues'])
        different=b['raw']!=a['raw']
        totals['changed']+=different
        for key in ('bass','registration'):
            if a[key]!=b[key]:note(key)
        for key,fields in [('roll',('mode','event','count','bridge')),('ending',('slot','mode')),('link',('event','bridge'))]:
            old=a['trace'].get(key)
            new=b['trace'].get(key)
            totals['before_'+key]+=bool(old)
            totals[key]+=bool(new)
            if old and (not new or any(old.get(f)!=new.get(f)for f in fields)):
                note('lost '+key,old.get('mode'),old.get('bridge'),b['trace']['attempts'])
            if new and not old:totals['new_'+key]+=1
        if 'rows' in b:
            coverage(b)
            if 'rows'in a:
                cmp=delta(a,b)
                changes.update(cmp)
                for item in ['bass','registration','lost_motion','lost_prior','lost_support']:
                    if cmp[item]:note(item,a['prior'],b['prior'])
        prev=a['trace'].get('roll')
        roll=b['trace'].get('roll')
        if prev:
            totals['oldJoin']+=prev.get('joined',0)
            totals['oldWith']+=bool(prev.get('joined',0))
        if roll:
            if prev:pairs.append((a,b))
            record=timing(b,cfg)
            facts=verify(b,cfg)
            stats.update(facts)
            totals.update(dict(groups=record['groups'],partners=len(record['extra']),
                withJoin=bool(record['extra']),bridge=bool(roll.get('bridge')),verified=record['verified']))
            details.append(dict(job=name,old=a['raw'],midi=b['raw'],type=roll['mode'],statistics=facts,**record))
        if different and not (prev or roll):note('changed outside roll')
        if different and prev and prev['mode']!='wave':note('changed other mode',prev['mode'])
    matched={k:summaries(rows)for k,rows in zip(('before','after'),zip(*pairs),strict=True)}
    out=dict(archive=spec('064')['after_sha256'],parent=spec('063')['after_sha256'],panel=k,summary=totals,
        changes=changes,stats=stats,problems=problems,warnings=warnings,rolls=details,paired=matched)
    (D/(k+'.json')).write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    print(k,totals,stats,len(problems),problems[:4],flush=True)
if __name__=='__main__':compare(sys.argv[1])

"""Test exchange guards on two fixed native room readings.

Use the paired practice flags plus CONTINUONET_EXCHANGE=1 in one fresh
process. Run .venv/bin/python -IB dev/practice/exchange_check.py --current
to test an updated exchange.py alone. Without --current, require the
original archived resource digest and report the historical guard failures.
No new fitting, listening examples or score generation.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import pickle
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'local/instrument_practice/low_fifth'
ARCHIVE = OUT/'cases/daf4f6b448be-room.json'
NAMES = ('73830-active-100','73834-active-100')
OTHER = '7f8d68763abfa7d502dfcfb2f140d16515927d860ed640cceceede3815bc9352'
sys.path.insert(0,str(HERE))
from balance_returns import digest,store


def snapshot(plan):
    """Catch even nonmusical changes in these in-process native objects."""
    return sha256(pickle.dumps(plan,protocol=5)).hexdigest()


def frame(p,i):
    """Only fields consumed by propose, from the live player before commitment."""
    e=p.env
    env=SimpleNamespace(organ=e.organ,enter={i:deepcopy(e.enter[i])},leave={i:deepcopy(e.leave[i])},
                        carry={i:deepcopy(e.carry[i])},sl={i:SimpleNamespace(event=e.sl[i].event)},
                        score={e.sl[i].event:dict(multi=e.score[e.sl[i].event]['multi'])})
    cad=SimpleNamespace(starts=set(p.kb.cad.starts),land=set(p.kb.cad.land))
    return SimpleNamespace(env=env,a=p.a,b=p.b,kb=SimpleNamespace(cad=cad),log=deepcopy(p.log),
                           forced=set(p.forced),meter_mask=set(p.meter_mask),hide_rhythm=set(p.hide_rhythm))


def native(api,case):
    """Capture the actual native action proposal and the plan the bridge issued."""
    from passage_audit import capture
    ex=api['exchange']
    attempts,proposals,reports=[],[],[]
    solve,propose=ex.reread,ex.propose
    def watch(p,i,proposal,o):
        before=snapshot(proposal)
        trial=propose(p,i,proposal,o)
        assert snapshot(proposal)==before
        if trial is not proposal and not proposals:
            proposals.append((frame(p,i),i,deepcopy(proposal),deepcopy(o)))
        return trial
    def read(native,args,kw,base,o):
        before=snapshot(base)
        trial=solve(native,args,kw,base,o)
        assert snapshot(base)==before
        attempts.append((base,trial,o))
        return trial
    with patch.object(ex,'reread',read),patch.object(ex,'propose',watch),patch.object(ex,'observe',reports.append):
        issued=capture(api,case['cfg'])
    assert issued['sha256']==case['sha256'] and issued['played']==case['seed']
    assert [{k:v for k,v in r.items() if k!='tag'} for r in case['contacts']]==issued['contacts']
    assert digest(reports)==digest(case['events'])
    (base,trial,o),=attempts
    assert proposals[0][-1]==o and reports[-1]['status']=='issued'
    for plan in (base,trial):
        api['reader'].verified24(plan)
    assert trial['fingering']['assignments']==case['fingers']
    return base,trial,o,proposals[0],reports


def projection(ex,base,trial,o):
    """Compute assignments independently and compare both solved and issued notes."""
    before=ex.index(base)
    after=ex.index(trial)
    expected=deepcopy(before)
    offsets=[]
    at=lambda t:ex.record.clock(base)[1](t/960)
    for part,other in (('early','late'),('late','early')):
        old,m,gap,prior=o[part]
        target=o[other][0]
        held=expected[prior,m,'R']
        moved=expected.pop((old,m,'R'))
        assert 'transfer' not in moved and 'transfer' not in held
        assert held['end']==old-gap and held['finger']==moved['finger']
        held['end']=target-gap
        expected[target,m,'R']=dict(moved,tick=target)
        assert at(target)-at(target-gap)>=.049 and at(target)-at(prior)>=.485
        assert at(target-gap)-at(prior)>=.20 and at(moved['end'])-at(target)>=.22
        partners=[f['pitch'] for f in after.values() if f['hand']=='R' and f['pitch']!=m
                  and f['tick']<=target-gap and f['end']>target]
        assert partners
        offsets.append(dict(pitch=m,old=old,target=target,gapMs=round(1000*(at(target)-at(target-gap)),3),
                            finger=held['finger'],partners=partners))
        for tick in (prior,old):
            for invalid in (dict(transfer=True),dict(finger=0)):
                rows=deepcopy(before)
                rows[tick,m,'R'].update(invalid)
                assert ex.projected(rows,o) is None
        rows=deepcopy(before)
        rows[target,m,'R']=dict(moved,tick=target)
        assert ex.projected(rows,o) is None
    assert after==expected and len(before)==len(after)
    for plan,rows in ((base,before),(trial,after)):
        seen=Counter((round(a['on']*960),round(a['end']*960),a['m'],a['hand']) for a in plan['actions'])
        assert seen==Counter((t,f['end'],m,h) for (t,m,h),f in rows.items())
    assert Counter((t,h)for t,_,h in after)==Counter((t,h)for t,_,h in before)
    assert all(a<=b for a,b in zip(ex.repetitions(after),ex.repetitions(before),strict=True))
    return offsets


def proposal_checks(ex,source):
    p,i,proposal,o=source
    frozen=snapshot((p,proposal))
    sample=ex.propose(p,i,proposal,o)
    assert sample is not proposal and sample[:2]==proposal[:2]
    assert ex.propose(p,i,None,o) is None and ex.propose(p,i+1,proposal,o) is proposal
    checked=[]
    def refused(label,frame=p,value=proposal):
        stamp=snapshot((frame,value))
        assert ex.propose(frame,i,value,o) is value,label
        assert stamp==snapshot((frame,value)),label
        checked.append(label)
    m=o['late'][1]
    for key in ('organ','enter','leave','carry','multi','start','landing','forced','meter_mask',
                'hide_rhythm','prior','simplified'):
        f=deepcopy(p)
        if key=='organ':f.env.organ=True
        elif key in ('enter','leave','carry'):getattr(f.env,key)[i].add(m)
        elif key=='multi':f.env.score[f.env.sl[i].event]['multi']=True
        elif key=='start':f.kb.cad.starts.add(i)
        elif key=='landing':f.kb.cad.land.add(i)
        elif key in ('prior','simplified'):f.log[-1][key]=True
        else:getattr(f,key).add(i)
        refused(key,f)
    for part,other in (('late','early'),('early','late')):
        old,m,gap,prior=o[part]
        target=o[other][0]
        c,h,t=deepcopy(proposal)
        c.pop(m)
        refused(part+' missing key',value=(c,h,t))
        c,h,t=deepcopy(proposal)
        t.remove((old,m,gap))
        refused(part+' missing tap',value=(c,h,t))
        c,h,t=deepcopy(proposal)
        t.append(((target+old)//2,m,gap))
        refused(part+' intervening tap',value=(c,h,t))
        f=deepcopy(p)
        f.log.append(dict(close07=dict(result='played',onsets=[prior],keys=[m],end=target-gap+1)))
        refused(part+' promise',f)
        f.log[-1]['close07']['end']-=1
        assert ex.propose(f,i,proposal,o)==sample
        f=deepcopy(p)
        f.log.append(dict(grip04=dict(id='fr-a-207',proposal=[
            (prior,target,m,'R','place',True),(target-gap,target,m+1,'R','grip04',True)])))
        refused(part+' grip overlap',f)
    assert snapshot((p,proposal))==frozen
    return checked


def mutation_checks(ex,reader,base,trial,o):
    expected=ex.projected(ex.index(base),o)
    assert ex.preserves(base,trial,expected)
    accepted=[]
    verified=[]
    fields=('seed','clock','gesture','mode','key','signature','bass','grip','registration','length',
            'foreignAssignment','foreignTransfer','extraAssignment','leftAction','rightPitch',
            'rightOnset','rightRelease','rightEvent','evidence')
    for label in fields:
        t=deepcopy(trial)
        finger=t['fingering']['assignments'][-1]
        right=next(a for a in reversed(t['actions']) if a['hand']=='R')
        if label=='seed':t['seed']=None
        elif label=='clock':t['trajectory'][1]['mpb']+=1
        elif label=='gesture':t['trajectory'][1]['action']=None
        elif label=='mode':t['trajectory'][1]['mode']=None
        elif label=='key':t['key']=None
        elif label=='signature':t['time_signature']=None
        elif label=='bass':t['bass']=None
        elif label=='grip':t['structure'][0]['voicing']=None
        elif label=='registration':t['registration']=None
        elif label=='length':t['length']+=1
        elif label=='foreignAssignment':finger['finger']=0
        elif label=='foreignTransfer':finger['transfer']=True
        elif label=='extraAssignment':t['fingering']['assignments'].append(finger.copy())
        elif label=='leftAction':next(a for a in t['actions'] if a['hand']=='L')['end']+=1/960
        elif label=='rightPitch':right['m']+=1
        elif label=='rightOnset':right['on']+=1/960
        elif label=='rightRelease':right['end']-=1/960
        elif label=='rightEvent':right['event']-=1
        elif label=='evidence':t['round024']['evidence']=None
        try:
            if ex.preserves(base,t,expected):accepted.append(label)
        except (ValueError,AssertionError,IndexError,KeyError,RuntimeError):
            pass
        try:
            reader.verified24(t)
            verified.append(label)
        except (ValueError,AssertionError,IndexError,KeyError,RuntimeError):
            pass
    return dict(tested=len(fields),acceptedByPreserves=accepted,acceptedByVerified24=verified)


def fallbacks(ex,base):
    """Exercise the real outer guard and inner patch stack on a fixed good parent."""
    frozen=snapshot(base)
    state=(ex.play.perform,ex.play.run,ex.speaking.plan,ex.speaking.renew)
    cases={}
    def run(label,event=None,*,kw=None,full=False,order=False):
        calls=[]
        events=[]
        def native(*a,**k):
            calls.append(True)
            if len(calls)>1 and event:
                if event is ex.voice15.Blocked:
                    raise event(0,'injected candidate refusal')
                raise event('injected candidate refusal')
            return base
        wrapper=ex.guarded(native)
        assert ex.guarded(wrapper) is wrapper
        with ExitStack() as stack:
            stack.enter_context(patch.object(ex,'observe',events.append))
            if full:
                # Every real playable offer qualifies in this budget-only test.
                stack.enter_context(patch.object(ex,'benefits',return_value=[1]*6))
            if order:
                stack.enter_context(patch.object(ex,'benefits',side_effect=order('ranking failure')))
            try:
                answer=wrapper(**(kw or {}))
                status='native' if answer is base else 'foreign'
            except (ValueError,OSError):
                if not order:raise
                status='propagated'
        assert snapshot(base)==frozen
        assert (ex.play.perform,ex.play.run,ex.speaking.plan,ex.speaking.renew)==state
        assert ex.intent_hold._active.get() is None
        assert status=='native' or order
        cases[label]=dict(status=status,attempts=len(calls)-1,
                          observations=[x['status'] for x in events])
        if kw:
            assert len(calls)==1 and not events
        elif not order:
            assert len(calls)-1==min(events[0]['eligible'],2)
            assert all(e['status']==('declined' if event else 'withdrawn') for e in events[1:])
            if full:assert events[0]['eligible']>2
    with ex.handoff.policy(dict(instrument='harpsichord'),1):
        run('ordinary withdrawal')
        run('all playable',full=True)
        for error in (ValueError,AssertionError,KeyError,IndexError,RuntimeError,ex.voice15.Blocked):
            run(error.__name__,error)
        for k,v in (('light',[1]),('continuation',{'after':None}),('bass',[1]),('passes',2)):
            run(k,kw={k:v})
        run('ranking',order=ValueError)
        run('calibration',order=OSError)
    return cases


def bridge_checks(api,case,base):
    ex=api['exchange']
    cfg=case['cfg']
    slot=case['events'][-1]['offer']['slot']
    class Response(dict):
        pass
    def call(config):
        payload=api['realize'](json.dumps(config))
        obj=Response(json.loads(payload))
        obj.wire=payload
        return obj
    def ordinary(config):
        with patch.object(ex,'METHOD','off'):
            answer=call(config)
        assert 'error' not in answer,answer.get('error')
        return answer
    original=ordinary(cfg)
    assert original['sha256']==base['round024']['sha256']
    records={}
    options=dict(light=dict(light=[slot]),silent=dict(silent=[slot]),
                 solo=dict(hands=[[slot,0,1,'solo']]),off=dict(florid=0),
                 organ=dict(instrument='organ'),repeat=dict(passes=2),
                 continuation=dict(continuation=dict(after=None,keep=None)))
    for k,change in options.items():
        spec=dict(cfg,**change)
        events=[]
        with patch.object(ex,'observe',events.append):
            output=call(spec)
        assert output.wire==ordinary(spec).wire and not events,k
        records[k]=dict(digest=digest(output),attempts=0)
    # Let the real optional solve run, then damage only the candidate.
    # The actual bridge must return the exact incoming ordinary response.
    solve=ex.reread
    for fault in ('foreignPitch','foreignClock','promise','withdrawal','exception','ranking'):
        events=[]
        def damage(native,args,kwargs,parent,offer):
            stamp=snapshot(parent)
            trial=solve(native,args,kwargs,parent,offer)
            assert stamp==snapshot(parent)
            if fault=='foreignPitch':
                next(a for a in reversed(trial['actions']) if a['hand']=='R')['m']+=1
            elif fault=='foreignClock':
                trial['trajectory'][-1]['mpb']+=1
            return trial
        def promise(p,i,proposal,o):
            if not proposal:return proposal
            _,m,gap,prior=o['late']
            limit=o['early'][0]-gap+1
            with patch.object(ex.commit34,'promises',return_value={(prior,m):limit}):
                return propose(p,i,proposal,o)
        propose=ex.propose
        with ExitStack() as stack:
            stack.enter_context(patch.object(ex,'observe',events.append))
            if fault=='withdrawal':
                stack.enter_context(patch.object(ex,'preserves',return_value=False))
            elif fault=='exception':
                stack.enter_context(patch.object(ex,'propose',side_effect=RuntimeError('trial failure')))
            elif fault=='ranking':
                stack.enter_context(patch.object(ex,'benefits',side_effect=ValueError('ranking failure')))
            elif fault=='promise':
                stack.enter_context(patch.object(ex,'propose',promise))
            else:
                stack.enter_context(patch.object(ex,'reread',damage))
            response=call(cfg)
        outcomes=[e['status'] for e in events if 'offer' in e]
        assert len(outcomes)<=2
        if fault not in ('foreignPitch','ranking'):
            assert outcomes and response.wire==original.wire,(fault,events)
        records[fault]=dict(originalBytes=response.wire==original.wire,digest=digest(response),
                            attempts=len(outcomes),outcomes=outcomes,error=response.get('error'))
    assert call(cfg)['sha256']==case['sha256']
    return records


def check(api,row):
    ex=api['exchange']
    base,trial,o,proposal,events=native(api,row)
    before=snapshot(base)
    result=dict(name=row['name'],baseline=base['round024']['sha256'],issued=row['sha256'],
                events=events,projection=projection(ex,base,trial,o),
                proposalRefusals=proposal_checks(ex,proposal),
                mutations=mutation_checks(ex,api['reader'],base,trial,o),
                fallbacks=fallbacks(ex,base),bridge=bridge_checks(api,row,base))
    assert before==snapshot(base)
    result['unchangedParent']=True
    print(row['name'],result['mutations'],[k for k,v in result['bridge'].items()
          if not v.get('originalBytes',True)],flush=True)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--current',action='store_true')
    args=cli.parse_args()
    archived=json.loads(ARCHIVE.read_bytes())
    assert all(os.environ.get('CONTINUONET_'+k)==str(v) for k,v in archived['flags'].items())
    import preview,form_test
    files,meta=preview.snapshot()
    resources={k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'}
    assert digest({k:v for k,v in resources.items() if k!='practice/exchange.py'})==OTHER
    assert meta['checkpoint']==archived['checkpoint']
    if not args.current:assert digest(resources)==archived['resources']
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=form_test.bridge()
    assert api['exchange'].METHOD=='room'
    assert sha256(Path(api['exchange'].__file__).read_bytes()).hexdigest()==resources['practice/exchange.py']
    print('Session',meta['session'],flush=True)
    rows={r['name']:r for r in archived['rows'] if r['name'] in NAMES}
    results=[check(api,rows[name]) for name in NAMES]
    output=OUT/'guards.json'
    allruns=json.loads(output.read_bytes()) if output.exists() else {}
    report=dict(reference=archived['session'],session=meta['session'],resources=digest(resources),
                policy=resources['practice/exchange.py'],test=sha256(Path(__file__).read_bytes()).hexdigest(),
                cases=results)
    allruns[meta['session'][:12]]=report
    store(output,allruns)
    print(output,flush=True)
    if args.current:
        # Keep a complete report even if a future reader regresses.
        for row in results:
            assert not row['mutations']['acceptedByPreserves'],row['mutations']
            assert all(v['status']=='native' for v in row['fallbacks'].values()),row['fallbacks']
            assert all(v.get('originalBytes',True) for v in row['bridge'].values()),row['bridge']


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    main()

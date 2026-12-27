"""Key, hand, cause and effect checks on the primary and divergent diagnostic pairs."""
from copy import deepcopy
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s,trial

def cancelled(token):
    """Interrupt after the first solve while evaluating the recurrent correction."""
    class StopTrial(Exception):pass
    mon=sys.monitoring
    code=s.mem.correction.__code__
    previous=deepcopy(token)
    def stop(frame,offset):raise StopTrial()
    mon.use_tool_id(5,'cancel')
    try:
        mon.register_callback(5,mon.events.PY_START,stop)
        mon.set_local_events(5,code,mon.events.PY_START)
        s.reader.chains(**s.B,continuation=dict(after=token))
    except StopTrial:pass
    else:raise AssertionError('No cancellation')
    finally:
        mon.set_local_events(5,code,0)
        mon.register_callback(5,mon.events.PY_START,None)
        mon.free_tool_id(5)
    assert previous==token and s.mem._active.get() is None and not s.commit31.preview(0)

def check_sequence(p,q):
    """Reassemble both retained hands exactly, reversing any pruning between jobs."""
    previous=s.physical(p)
    future=s.physical(q)
    log=q['round024']['join29']
    assert log['before']==s.hand(p)['digest'] and log['resolved']==s.hand(p)['body']['owed']
    assert s.hand(q)['body']['starts']==[0]
    joined=s.contact29._join(previous,future,log['pause_ms'],future['rows'])
    assert s.contact29._valid(joined)
    assert s.mr09.verify(q,s.keyaudit.decode(s.reader.verified51(q)))==q['mr09']['joined']
    for v in (p,q):
        w=s.physical(v)
        t=s.keyaudit.clock(w['tempo'])
        actual=sorted(s.contact29._note(x) for x in w['rows'])
        expected=sorted((a,min(b,w['cut']),m,h) for a,b,m,h in s.keyaudit.decode(s.reader.verified51(v))[0]
                  if v is q or t(w['cut'])-t(a)>10*960000)
        assert expected==actual
    return joined

def changed(first,second):
    """Current slot-relative note and assignment differences."""
    rows=[s.physical(p)['rows'] for p in (first,second)]
    notes=[[s.contact29._note(r) for r in w] for w in rows]
    changed_notes=[[q for q in ns if q not in other] for ns,other in (notes,notes[::-1])]
    changed_fingers=[[r for r in ns if r not in other] for ns,other in (rows,rows[::-1])]
    return dict(notes=changed_notes,fingers=changed_fingers)

def interrupted_boundary(seed,stroke):
    out=[]
    for label,kw in [('plain',{}),('stroke',dict(stroke=stroke))]:
        try:
            p=s.reader.chains(**dict(s.A,seed=seed,continuation=dict(keep=10),**kw))
            s.verify(p)
            assert 'ground51' not in s.hand(p)['body']
            q,_,summary=trial.follow(s.hand(p))
            assert not q['round024'].get('memory42',{}).get('offers')
            check_sequence(p,q)
        except s.reader.NoReading as ex:
            out.append(dict(label=label,error=str(ex)[:260]))
        else:out.append(dict(label=label,stroke=p.get('strokes24',{}).get('status'),sha=summary['sha']))
    return out

def inspect(first,which,expected):
    pair=trial.pair(first,which)
    seed=first['seed']
    event=which['local']
    data=dict(seed=seed,earlier_event=event,mode=which['mode'],results=[])
    answers=[]
    clocks=[]
    for label,p in zip(('plain','stroke'),pair):
        token=s.hand(p)
        if label=='stroke':cancelled(token)
        q,base,summary=trial.follow(token)
        assert summary==expected[label]
        combined=check_sequence(p,q)
        answers.append(q)
        clocks.append(combined['tempo'])
        obs=s.history(p)+s.measured30.remember(base)[:4]
        xs=[r['x'] for r in obs]
        scores={}
        if summary['target']:
            z=summary['draw']
            for mode in ('full','timing','recent','prior-muted','cue-muted','performed-muted'):
                delta=(s.mem.net.score(xs,16-event,'cue-muted') if mode=='performed-muted'
                       else s.mem.net.score(xs,12,mode))
                v=[z[0],z[1]-delta/2,z[2]+delta/2]
                scores[mode]=[delta,max(range(3),key=v.__getitem__)]
            assert scores['full']==[summary['target']['delta'],summary['target']['choice']]
        data['results'].append(dict(result=summary,contacts=len(combined['rows']),
                    pause=q['round024']['join29']['pause_ms'],scores=scores))
    if expected['positive']:
        for mode in ('timing','recent','prior-muted','performed-muted'):
            assert data['results'][0]['scores'][mode]==data['results'][1]['scores'][mode]
    assert clocks[0]==clocks[1]
    data['interrupted']=interrupted_boundary(seed,dict(mode=which['mode'],event=event))
    data['cancel_replay']=True
    data['earlier_diff']=changed(*pair)
    data['later_diff']=changed(*answers)
    time=s.keyaudit.clock(s.physical(answers[0])['tempo'])
    data['target_ms']=round(time(4*960)/960000,4)
    data['return_movements']=[[[m,round((time(a)-time(4*960))/960000,4),
          round((time(b)-time(4*960))/960000,4)] for a,b,m,h in ns if 4*960<=a<5*960]
          for ns in data['later_diff']['notes']]
    direct=s.keyaudit.clock(s.physical(pair[0])['tempo'])
    data['earlier_ms']=round(direct(event*960)/960000,4)
    data['earlier_movements']=[[[m,round((direct(a)-direct(event*960))/960000,4),
          round((direct(b)-direct(event*960))/960000,4)] for a,b,m,h in ns if event*960<=a<(event+1)*960]
          for ns in data['earlier_diff']['notes']]
    data['identical_registration']=answers[0]['registration']==answers[1]['registration']
    data['same_prior_to_target']=all(r['tick']>=3840 for group in data['later_diff']['fingers'] for r in group)
    data['same_lower']=all(r['track']==2 for group in data['later_diff']['fingers'] for r in group)
    if expected['positive']:
        assert data['same_prior_to_target'] and data['same_lower'] and data['identical_registration']
        before,after=[s.measured30.remember(v) for v in answers]
        assert before[:4]==after[:4]
        data['flags_at_target']=[int(v[4]['x'][0]+.5) for v in (before,after)]
        data['changed_later_rows']=[k for k,(x,y) in enumerate(zip(before,after)) if x!=y]
    return data

if __name__=='__main__':
    s.start()
    tails=[]
    for extra,name in [(False,'primary'),(True,'explore')]:
        plans=list(trial.items(extra))
        rows=[json.loads(x) for x in (s.OUT/(name+'.jsonl')).read_text().splitlines()]
        assert len(rows)==len(plans)
        for r,(base,item) in zip(rows,plans):
            if 'error' in r:continue
            if not r['different'] and r['plain']['hand']!=r['stroke']['hand']:
                hands=[]
                for label,v in zip(('plain','stroke'),trial.pair(base,item)):
                    out,_,summary=trial.follow(s.hand(v))
                    assert summary==r[label]
                    check_sequence(v,out)
                    hands.append(s.hand(out)['body'])
                a,b=hands
                assert dict(a,history30=b['history30'])==b and a['closed'] and b['closed']
                delta=[k for k,(x,y) in enumerate(zip(a['history30'],b['history30'],strict=True)) if x!=y]
                assert delta==[0] and item['local']==9
                tails.append(dict(seed=base['seed'],event=item['local'],history_delta=delta))
            if extra and not (r['different'] or r['decision']) or '--tails-only' in sys.argv:continue
            data=inspect(base,item,r)
            f=s.OUT/f"proof-{base['seed']}-{item['local']}.json"
            f.write_text(json.dumps(data,indent=1)+'\n')
            print(f.name,data['interrupted'],flush=True)
    (s.OUT/'tails.json').write_text(json.dumps(tails)+'\n')

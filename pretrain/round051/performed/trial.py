"""Both complete calls use the ordinary native entry point, with a single explicit earlier stroke."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s

def follow(prior):
    old=[]
    mon=sys.monitoring
    code=s.mem.opportunities.__code__
    def see(c,offset):
        old.append(sys._getframe(1).f_locals['p'])
    mon.use_tool_id(5,'performed')
    try:
        mon.register_callback(5,mon.events.PY_START,see)
        mon.set_local_events(5,code,mon.events.PY_START)
        q=s.reader.chains(**s.B,continuation=dict(after=prior))
    finally:
        mon.set_local_events(5,code,0)
        mon.register_callback(5,mon.events.PY_START,None)
        mon.free_tool_id(5)
    raw=s.verify(q)
    t=q['round024']
    m=t.get('memory42',{})
    assert t['join29']['before']==prior['digest']
    base=old[0] if old else q
    assert s.midi(base)==m.get('reference',s.midi(q))
    assert s.history(q)==(s.measured30.checked(prior['body'])+s.measured30.remember(q))[-16:]
    slot=next((x for x in m.get('offers',[]) if x['event']==4),None)
    draw=None
    if slot:
        x=s.measured30.checked(prior['body'])+s.measured30.remember(base)[:4]
        assert len(x)==16 and slot['lag']==12 and slot['kind']=='ground51'
        assert slot['delta']==s.mem.net.score([n['x'] for n in x],12,'full')
        draw=base['voicelines'][4]['draw42']
    pitches=s.mem.witness(q,raw,4)[1]
    return q,base,dict(sha=s.midi(q),base=s.midi(base),hand=s.hand(q)['digest'],status=m.get('status'),
        answer=m.get('event'),attempts=m.get('attempts',[]),target=slot,draw=draw,pitches=pitches)
def pair(first,which):
    a=dict(s.A,seed=first['seed'],continuation=s.CUT)
    stroke=dict(mode=which['mode'],event=which['local'])
    plain=s.reader.chains(**a)
    trial=s.reader.chains(**a,stroke=stroke)
    s.verify(plain);s.verify(trial)
    assert trial['strokes24']['status']=='explicit' and s.check_change(plain,trial,stroke['event'])
    for v,reference in [(plain,first),(trial,which)]:
        assert s.midi(v)==reference['sha'] and s.hand(v)['digest']==reference['digest']
    return plain,trial

def test(first,which):
    seed=first['seed']
    row=dict(seed=seed,event=which['local'],mode=which['mode'],initial=which['before'])
    try:
        slots=pair(first,which)
        answers=[follow(s.hand(p)) for p in slots]
    except s.reader.NoReading as ex:return dict(row,error=str(ex)[:260])
    a,b=answers
    left,right=a[2],b[2]
    row.update(plain=left,stroke=right,equal_source=left['base']==right['base'],
               changed_target=left['pitches']!=right['pitches'],different=left['sha']!=right['sha'])
    assert row['equal_source'] and left['draw']==right['draw']
    row['decision']=bool(left['target'] and right['target'] and left['target']['choice']!=right['target']['choice'])
    row['positive']=row['decision'] and row['changed_target'] and 4 in (left['answer'],right['answer'])
    print(seed,row['event'],row['mode'],row['initial'],[round(z['target']['delta'],4) if z['target'] else None for z in (left,right)],
          [z['answer']for z in (left,right)],row['changed_target'],row['decision'],flush=True)
    return row

def items(extra):
    for seed in s.SEEDS:
        first=json.loads((s.OUT/f'{seed}.json').read_bytes())
        if 'error' in first:continue
        options=json.loads((s.OUT/f'extra-{seed}.json').read_bytes()) if extra else [first['primary']]
        for item in options:
            if 'mode' in item:yield first,item
if __name__=='__main__':
    s.start()
    extra='--extra' in sys.argv
    path=s.OUT/('explore.jsonl' if extra else 'primary.jsonl')
    with path.open('w') as f:
        for first,item in items(extra):
            row=test(first,item)
            f.write(json.dumps(row)+'\n')
            f.flush()

"""Recheck issued hands, entry decisions, and forced refusals on the combined mount."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview,form_test
from declined_split import witness,RESOURCES
from passage_audit import capture

ROOT=preview.ROOT/'local/instrument_practice'
BASE=ROOT/'balance'
CONTROL='6a1dc5aeab3f'


def plan(api,c,native):
    reader=api['reader']
    plans=[]
    def observe(*args,**kwargs):
        p=native(*args,**kwargs)
        plans.append(p)
        return p
    with patch.object(reader,'chains',observe):
        issued=capture(api,c)
    w=witness(plans[-1])
    assert w['midi']==issued['sha256'] and issued['played']==c['seed']
    return w,issued


def proof(left,right):
    for k in ('tempo','bass','seed'):
        assert left[k]==right[k]
    updates=[]
    for i,(a,b) in enumerate(zip(left['trajectory'],right['trajectory'],strict=True)):
        assert all(a[k]==b[k] for k in ('mpb','action','mode','donor'))
        if a['feedback']!=b['feedback']:
            updates.append(i)
    old,new=[r['assignments'] for r in (left,right)]
    if left['midi']==right['midi']:
        assert old==new and not updates
        return None
    before,=[f for f in old if f not in new]
    short,returned=sorted([f for f in new if f not in old],key=lambda n:n['tick'])
    assert len(new)==len(old)+1 and before['hand']=='R' and 'transfer' not in before
    assert short==dict(before,end=short['end']) and returned==dict(before,tick=returned['tick'])
    assert before['tick']<short['end']<returned['tick']<before['end']
    at=right['seconds'][new.index(returned)][0]
    up=right['seconds'][new.index(short)][1]
    partner=min(abs(on-at) for f,(on,_) in zip(old,left['seconds']) if f['hand']=='R')
    assert at-up>=.048 and partner<=.0561 and updates
    return dict(finger=before['finger'],m=before['pitch'],original=before['tick'],
                up=short['end'],tick=returned['tick'],end=before['end'],
                on=at,reset=at-up,partner=partner,observations=updates)


def run(api,c,label,x,y=None):
    r=api['reader']
    guard=api['inner_balance']
    native=r.chains
    assert native._inner_balance
    left,base=plan(api,c,native.__wrapped__)
    actions=[]
    def report(stage,offer,status):
        actions.append(dict(stage=stage,offer=offer,status=status))
    with patch.object(guard,'observed',report):
        right,after=plan(api,c,native)
    assert base['sha256']==x and (not y or after['sha256']==y)
    addition=proof(left,right)
    if addition:
        assert actions[-1]['status']=='issued'
        with patch.object(guard,'intact',return_value=False) as refuse:
            assert capture(api,c)==base and refuse.called
    else:
        assert after==base
    print(label,addition and [addition['m'],addition['finger'],round(addition['on'],3)],flush=True)
    return dict(name=label,old=x,new=after['sha256'],extra=addition,decisions=actions,
                counts=[len(z['assignments']) for z in (left,right)])


def main():
    assert __debug__ and preview.BALANCE
    with patch.object(preview,'BALANCE',False),patch.object(preview,'PAIRED',False):
        control,_=preview.snapshot()
    hashes={k:sha256(v).hexdigest() for k,v in control.items() if k!='checkpoint.json'}
    assert sha256(json.dumps(hashes,sort_keys=True,separators=(',',':')).encode()).hexdigest()==RESOURCES
    files,meta=preview.snapshot()
    print(meta['session'],flush=True)
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=form_test.bridge()
    checks=[]
    for name in ('pedal-0','pedal-25','pedal-50','pedal-75','pedal-100','bb-50','bb-100'):
        old=json.loads((ROOT/f'handoff/listen/8855/{name}.json').read_bytes())
        checks.append(run(api,old['config'],name,old['bridge']['sha256']))
    def load(prefix):
        return json.loads((BASE/f'panel/{prefix}.json').read_bytes())['rows']
    prefix=meta['session'][:12]
    for old,new in zip(load(CONTROL),load(prefix),strict=True):
        assert old['name']==new['name'] and old['cfg']==new['cfg']
        if new['sha256']==old['sha256']:
            assert old==new
            continue
        checks.append(run(api,new['cfg'],new['name'],old['sha256'],new['sha256']))
    # The optional solve cannot consume another seed even when clock or
    # gesture restoration fails in the native reader.
    policy=api['inner_balance']
    active=api['reader'].chains
    first=next(new for old,new in zip(load(CONTROL),load(prefix),strict=True)
               if new['group'] in ('repeated','isolated') and old['sha256']!=new['sha256'])
    with patch.object(api['reader'],'chains',active.__wrapped__):
        ordinary=capture(api,first['cfg'])
    for error in (ValueError,RuntimeError,KeyError,IndexError,AssertionError):
        with patch.object(policy.intent_hold,'policy',side_effect=error) as reject:
            assert capture(api,first['cfg'])==ordinary and reject.called
    # Check deliberately protected keys, a rest, a different instrument
    # and an outer repeat. balance_catalog covers continuations.
    c=first['cfg']
    for update in [dict(silent=[1]),dict(passes=2),dict(instrument='organ'),dict(florid=0),
                   dict(hands=[[0,0,1,'bare']]),dict(light=[0])]:
        cfg=dict(c,**update)
        with patch.object(api['reader'],'chains',active.__wrapped__):
            expected=api['realize'](json.dumps(cfg))
        with patch.object(policy,'offers',side_effect=AssertionError('should bypass')):
            assert api['realize'](json.dumps(cfg))==expected and 'error' not in json.loads(expected)
    out=BASE/prefix
    out.mkdir(exist_ok=True)
    (out/'hands.json').write_text(json.dumps(dict(session=meta['session'],resources=RESOURCES,
        policy={k:sha256(files['practice/'+k]).hexdigest()
                for k in ('intent_hold.py','inner_balance.py','paired_balance.py') if 'practice/'+k in files},
        checks=checks),indent=1)+'\n')
    print('Verified',len(checks),'readings and forced withdrawal of each change',flush=True)


if __name__=='__main__':main()

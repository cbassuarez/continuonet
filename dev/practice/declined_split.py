"""Inspect declined renewals under the 63814 reader without mounting a trial.

.venv/bin/python -IB dev/practice/declined_split.py
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'local/instrument_practice'
OUT = LOCAL/'balance/declined'
sys.path.insert(0, str(HERE))
SOURCE = '6a1dc5aeab3f'
RESOURCES = '277450ee2fbc8792c05987f2e2951f4f6761becf8d602c931650b648e8f672a1'


def mount():
    for name in ('OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[name] = '1'
    for key in list(os.environ):
        if key.startswith('CONTINUONET_') and key != 'CONTINUONET_SITE':
            del os.environ[key]
    flags = dict(ROUND=120, SPEAK=2, ENTRANCE=2, BOW_RHYTHM=1, SLUR=1, FIGURE=1,
                 INSIDE=1, SECOND=1, UNISSON=1, HANDOFF=1, SUSTAIN=2, PLACEMENT=1,
                 BOW_BARS=1, STRAIN_PLACEMENT=1)
    for k, v in flags.items():
        os.environ['CONTINUONET_'+k] = str(v)
    import preview, form_test
    files, info = preview.snapshot()
    assets = {k:sha256(v).hexdigest() for k,v in files.items() if k != 'checkpoint.json'}
    assert sha256(json.dumps(assets,sort_keys=True,separators=(',',':')).encode()).hexdigest() == RESOURCES
    with patch.object(preview, 'snapshot', return_value=(files,info)):
        return form_test.bridge(), info


def witness(plan):
    import reader, keyaudit, substitution15, record
    midi = reader.verified24(plan)
    raw = keyaudit.decode(midi)
    assignments = plan['fingering']['assignments']
    assert raw[2] == 960 and keyaudit.scan(*raw)['passed']
    assert substitution15.verify(*raw, assignments)
    at = record.clock(plan)[1]
    return dict(midi=sha256(midi).hexdigest(), seed=plan['seed'], assignments=assignments,
                retries=plan['fingering']['retries'], tempo=raw[1],
                bass=[at(q) for _,q,*_ in plan['bass']],
                trajectory=plan['trajectory'], seconds=[(at(n['tick']/960),at(n['end']/960))
                                                      for n in assignments])


def describe(base, trial, offers):
    import handoff
    a, b = witness(base), witness(trial)
    assert a['tempo'] == b['tempo'] and a['bass'] == b['bass'] and a['seed'] == b['seed']
    assert all(base[k] == trial[k] for k in ('structure','registration','bass'))
    diff = {k:[i for i,(x,y) in enumerate(zip(a['trajectory'],b['trajectory'],strict=True))
               if x[k]!=y[k]] for k in ('action','mode','donor','observed','feedback','probabilities','mpb')}
    assert not diff['mpb']
    before = [x for x in a['assignments'] if x not in b['assignments']]
    after = [x for x in b['assignments'] if x not in a['assignments']]
    return dict(passed=handoff.preserves(base,trial,offers), offers=sorted(offers),
                earlier=before, proposed=after, changed=diff, base=a, trial=b)


def issue(api, config, *, hold=False, nested=False, fault=None):
    import intent_hold, play, reader, placement, handoff
    from r071 import respond71
    from passage_audit import capture
    baseline = reader.chains
    assert baseline._placement and baseline.__wrapped__._handoff
    native = baseline.__wrapped__.__wrapped__
    original = handoff.preserves
    calls, plans, snapshots = [], [], []
    old_run, old_anchor = play.run, respond71.anchor

    def check(a,b,offers):
        plans.append((a,b,offers))
        return original(a,b,offers) and fault != 'withdraw'

    # Put the policy around only the second call inside handoff.guarded.
    # The existing solve, clock, refusals and outer timing guard remain live.
    def optional(*args,**kw):
        if handoff.probing.get():
            p = native(*args,**kw)
            snapshots.append(p)
            return p
        if not handoff.enabled.get():
            return native(*args,**kw)
        calls.append('held')
        with intent_hold.policy(snapshots[-1]):
            if fault == 'error':
                raise RuntimeError('test withdrawal')
            if fault == 'clock':
                perform = play.perform
                def drift(*a,**opts):
                    opts['clock33'] = [r['mpb']+1 for r in snapshots[-1]['trajectory']]
                    return perform(*a,**opts)
                with patch.object(play,'perform',drift):
                    return native(*args,**kw)
            return native(*args,**kw)

    read = placement.guarded(handoff.guarded(optional)) if hold else baseline

    def outer(*args,**kw):
        first = read(*args,**kw)
        clock = [r['mpb'] for r in first['trajectory']]
        perform = play.perform
        def matched(*a,**opts):
            if opts.get('clock33') is None:
                opts['clock33'] = clock
            return perform(*a,**opts)
        with patch.object(play,'perform',matched), intent_hold.policy(first):
            other = read(*args,**kw)
        assert reader.verified24(other) == reader.verified24(first)
        return other

    with patch.object(reader,'chains',outer if nested else read), patch.object(handoff,'preserves',check):
        issued = capture(api,config)
    assert issued['played'] == config['seed']
    assert play.run is old_run and respond71.anchor is old_anchor and intent_hold._active.get() is None
    assert not handoff.enabled.get() and not handoff.probing.get()
    if fault:
        assert calls == ['held'] and issued['sha256'] == snapshots[-1]['round024']['sha256']
    if nested:
        assert len(calls) == len(plans) == 2
    return issued, plans


def guard_checks(base, conflict):
    import intent_hold, play
    from r071 import respond71
    from pedal_improv import KEYBOARD
    # A changed gesture under an unchanged MIDI digest is still stale evidence.
    stale = deepcopy(base)
    stale['trajectory'][0]['action'] ^= 1
    for sample in (stale, dict(base,trajectory=base['trajectory'][:-1]),
                   dict(base,round024=dict(base['round024'],join29={})), dict(base,instrument='organ')):
        try:
            with intent_hold.policy(sample):
                raise AssertionError('Invalid source accepted')
        except ValueError:
            pass
    token = KEYBOARD.set(False)
    try:
        try:
            with intent_hold.policy(base):
                raise AssertionError('Viol projection accepted')
        except ValueError:
            pass
    finally:
        KEYBOARD.reset(token)
    with intent_hold.policy(base):
        try:
            with intent_hold.policy(conflict):
                raise AssertionError('Conflicting nested source accepted')
        except ValueError:
            pass
    env = SimpleNamespace(tag=base, score=[dict(b=m,on=q,d=d) for m,q,d,_ in base['bass']],
                          clock33=[r['mpb'] for r in base['trajectory']])
    prior = object()
    def earlier(k):
        return prior if k == 0 else None
    def probe(*args,**kw):
        return respond71.anchor(0), respond71.anchor(1)
    with patch.object(respond71,'anchor',earlier), patch.object(play,'run',probe):
        with intent_hold.policy(base):
            row = base['trajectory'][1]
            assert play.run(env,base['seed'],detail=True) == (prior,(row['action'],row['mode']))
            for kw in (dict(seed=base['seed']+1,detail=True),dict(seed=base['seed'],detail=False),
                       dict(seed=base['seed'],history='intent',detail=True)):
                try:
                    play.run(env,**kw)
                    raise AssertionError('Incompatible reader accepted')
                except ValueError:
                    pass
        assert play.run is probe and respond71.anchor is earlier


def main():
    assert __debug__
    api, info = mount()
    import intent_hold
    controls = json.loads((LOCAL/'middle'/SOURCE/'issued.json').read_bytes())
    study = dict(session=info['session'], checkpoint=info['checkpoint'], resources=RESOURCES,
                 policy=sha256(Path(intent_hold.__file__).read_bytes()).hexdigest(), cases={})
    for control in controls['control']:
        label = control['label']
        raw = json.loads((LOCAL/'handoff/listen/8855'/(label+'.json')).read_bytes())
        config = raw['config']
        current, free = issue(api,config)
        changed, held = issue(api,config,hold=True)
        assert current['sha256'] == control['sha256']
        assert len(free) == len(held) <= 1
        row = dict(original=current, candidate=changed)
        if held:
            old = row['unconstrained'] = describe(*free[0])
            new = row['constrained'] = describe(*held[0])
            assert old['base'] == new['base'] and old['offers'] == new['offers']
            assert current['sha256'] == old['trial' if old['passed'] else 'base']['midi']
            assert new['passed'] and changed['sha256'] == new['trial']['midi']
            assert not any(new['changed'][k] for k in ('action','mode','donor'))
            assert new['changed']['feedback'] and new['changed']['probabilities']
            assert len(new['earlier']) == 1 and len(new['proposed']) == 2
            t,m,up,on,end = new['offers'][0]
            original, = new['earlier']
            assert (t,m,end) == (original['tick'],original['pitch'],original['end'])
            assert new['proposed'] == [dict(original,end=up),dict(original,tick=on)]
            if old['passed']:
                assert current == changed
            else:
                assert issue(api,config,hold=True,nested=True)[0] == changed
                row['withdrawn'] = {}
                for fault in ('error','clock','withdraw'):
                    got,_ = issue(api,config,hold=True,fault=fault)
                    assert got == current
                    row['withdrawn'][fault] = got['sha256']
                guard_checks(*free[0][:2])
        else:
            assert current == changed
        study['cases'][label] = row
        print(label,current['sha256'][:12],changed['sha256'][:12],flush=True)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'audit.json').write_text(json.dumps(study,allow_nan=False,indent=1)+'\n')


if __name__ == '__main__':
    main()

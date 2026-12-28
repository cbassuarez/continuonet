"""R115 sectional pickups. Run CONTINUONET_ROUND=115 .venv/bin/python -IB dev/practice/upbeat_test.py."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import form_test


def example(order, strains, meter, style, seed=71144):
    # Short original examples. A repeat occurs inside the bar.
    parts = [strains[k] for k in order]
    counts = [len(text.replace('|', ' ').split()) for text in parts]
    kind = 'binary' if order == 'AABB' else 'rondeau'
    return dict(form=dict(kind=kind, order=list(order), counts=counts), text=' '.join(parts),
                key='C', meter=meter, style=style, seed=seed, school='continuo', tries=4, passes=1,
                closing='key', timing='auto', instrument='harpsichord', bpm=104, florid=1.)


def verify_pulses(plan, history):
    # Reconstruct each joined pulse from the committed keys and tempo. Keep
    # a whole continuous clock across cuts, independent of the reader's cache.
    import keyaudit
    from r110 import prefix110 as core
    join = plan['round024']['join29']
    body = join['after']['body']
    rec = body['pulse110']
    period, width = core.size(rec['meter'])
    lower, upper, tempo = history
    origin = lower[-1][1] if lower else 0
    lower.extend((origin + round(t*960), origin + round((t+d)*960), m)
                 for m,t,d,_ in plan['bass'][:join['keep']])
    start = body['starts'][-1]
    physical = body['physical']
    upper.extend((origin + key['tick'] - start, origin + key['end'] - start, key['pitch'])
                 for key in physical['rows'] if key['track'] == 2 and key['tick'] >= start)
    tempo.extend((origin + t - start, rate) for t,rate in physical['tempo'] if t >= start)
    clock = keyaudit.clock(tempo)
    phase = rec['phase']
    starts = range(-phase % width, lower[-1][1] - phase % width, width)
    limit = period * core.BAR_LIMIT
    assert rec['trim'] == (len(starts) > limit)
    assert rec['words'] == [core.encode(*core.observe(lower, upper, clock, width, t))
                            for t in starts[-limit:]]


def observed(api, c, phase, prior='', history=None):
    # Observe the exact successful plan behind each scheduled section. A correct
    # looking barline in the browser does not prove a downbeat inside the reader.
    import figures
    from r110 import prefix110
    sig = list(map(int, c['meter'].split('/')))
    meter = float(Fraction(c['meter'])) * 4
    events = figures.read(c['text'], c['key'], meter)['events']
    chains = api['reader'].chains
    plans = []
    if history is None:
        history = ([], [], [])

    def capture(**kw):
        plan = chains(**kw)
        plans.append(plan)
        return plan

    with patch.object(api['reader'], 'chains', capture):
        result = form_test.run(api, c, prior)
    for plan, section in zip(plans, result['trace']['sections'], strict=True):
        assert section.get('phase', 0) == phase
        start, stop = section['first'], section['stop']
        join = plan['round024']['join29']
        keep = join['keep']
        assert keep == (stop - start if not join['after']['body']['closed'] else None)
        assert len(plan['bass']) == stop - start + (2 if keep else 0)
        assert plan['bass'][0][1] == 0
        assert all((b,d) == (events[(start+i)%len(events)][0], events[(start+i)%len(events)][2])
                   for i, (b,t,d,_) in enumerate(plan['bass']))
        for s in plan['structure']:
            assert s['beat'] == (s['t'] + phase) % meter, s
        assert any(s['beat'] == 0 and s['t'] == (meter-phase)%meter for s in plan['structure'])
        if keep:
            assert plan['bass'][keep][1] % meter == 0
            preview = [s for s in plan['structure'] if s['event'] >= keep]
            assert preview[0]['beat'] == phase
            signed = join['after']['body']
            state = prefix110.validate(signed)
            assert state.get('phase', 0) == round(phase*960)
            assert state['meter'] == sig
            assert signed['physical']['cut']-signed['starts'][-1] == round(plan['bass'][keep][1]*960)
            if phase:
                verify_pulses(plan, history)
    return result


def tests(api):
    assert '_pickup_sections' in api, 'Run this check with CONTINUONET_ROUND=115'
    binary = example('AABB', dict(
        A='G2*1 | C3*2 F3*1 G2*1 | C3*3',
        B='G2*1 | F3*1 D3*1 G2*2 | C3*3'), '2/2', 'bourree')
    lead = ' '.join(binary['text'].replace('|',' ').split()[:2])
    keep = sum(binary['form']['counts'])
    history = ([], [], [])
    first = observed(api, dict(binary, finish=lead, continuation=dict(after=None, keep=keep)), 3, history=history)
    carry = first['join29']['after']
    second = observed(api, dict(binary, continuation=dict(after=carry, keep=None)), 3,
                      prior='AABB', history=history)
    assert second['join29']['before'] == carry['digest']
    # Same pitches, figures, seed, duration and form, no written pickup.
    plain = dict(binary, text=binary['text'].replace(' | ', ' '))
    other = observed(api, dict(plain, finish=lead, continuation=dict(after=None, keep=keep)), 0)
    assert other['notes'] != first['notes']
    assert other['join29']['after']['body']['form106']['score'] != carry['body']['form106']['score']
    bad = dict(plain, continuation=dict(after=carry, keep=None))
    assert 'Continuation belongs to another form' in json.loads(api['realize'](json.dumps(bad)))['error']
    broken = deepcopy(binary)
    broken['text'] = broken['text'].replace('G2*1 | F3*1','G2*1 F3*1',1)
    assert 'Strain loses the pickup' in json.loads(api['realize'](json.dumps(broken)))['error']

    # A two-note pickup in the refrain, a one-note pickup in B and a
    # two-figure pickup in C. All three meet at the same place in the bar.
    rondo = example('ABACA', dict(
        A='G2*1 A2*1 | C3*2 F3*1 G2*1 | C3*2',
        B='E3*2 | F3*2 D3*1 G2*1 | C3*2',
        C='G2:6-5*2 | A2*2 D3*1 G2*1 | C3*2'), '2/2', 'gavotte')
    observed(api, dict(rondo, instrument='organ'), 2)
    eighth = example('AABB', dict(
        A='G2*0.5 | C3*0.5 F3*0.5 G2*0.5 | C3*1',
        B='E3*0.5 | F3*0.5 D3*0.5 G2*0.5 | C3*1'), '3/8', 'passepied')
    observed(api, dict(eighth, instrument='viol'), 1)


def catalog(api):
    context = dict(modules=api['modules'], instrument='harpsichord', seed=71102)
    script = ['node', HERE/'form_test.mjs']
    cases = json.loads(subprocess.check_output([*script, '--context'], input=json.dumps(context),
                                               cwd=form_test.ROOT, text=True))
    readings = {}
    for name, phase in [('Bourrée', 3), ('Gavotta', 2), ('Passepied', 1), ('Rondeau', 2)]:
        print(name, 'entry beat offset', phase, flush=True)
        readings[name] = observed(api, cases[name], phase)
    subprocess.run([*script, '--play'], input=json.dumps(dict(context, readings=readings)),
                   cwd=form_test.ROOT, check=True, text=True)


if __name__ == '__main__':
    api = form_test.bridge()
    tests(api)
    if '--catalog' in sys.argv:
        catalog(api)

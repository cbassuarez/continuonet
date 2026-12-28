"""Compare the native R120 viol's repeat memory with written bar numbers.

Run .venv/bin/python -IB dev/practice/bow_bar_check.py from the checkout.
Original exercises only. No edits to the mounted player, samples or old takes.
"""
from collections import Counter, defaultdict
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from handoff_panel import FLAGS, PIN


def exercises():
    # (A, B, meter, pickup duration), with complementary tails when required.
    first = 'C3*2 F3*2 | D3*2 E3*2 | A2*2 D3*2 | G2*2 C3*2'
    second = 'E3*2 A2*2 | F3*2 G3*2 | C3*2 F3*2 | G2*2 C3*2'
    pickup = ('C3*1 | F3*2 D3*2 | E3*2 A2*2 | D3*2 G2*2 | C3*3',
              'E3*1 | A2*2 F3*2 | G3*2 C3*2 | F3*2 G2*2 | C3*3')
    hold = 'C3*6 F3*2 | A2*2 D3*2 | G2*2 C3*2'
    longer = 'C3*10 F3*2 | G2*2 C3*2'
    compound = ('C3*4.5 F3*1.5 | A2*1.5 D3*1.5 | G2*1.5 C3*1.5',
                'E3*1.5 A2*1.5 | F3*1.5 G3*1.5 | C3*1.5 F3*1.5 | G2*1.5 C3*1.5')

    def case(name, a=first, b=second, silence=(), pickup=0, meter='4/4',
             passes=1, order='AABB', asym=False):
        section = dict(A=a, B=b, C=first)
        blocks = [section[k] for k in order]
        counts = [len(x.replace('|', ' ').split()) for x in blocks]
        silent = []
        for j, k in enumerate(order):
            if k == 'A' and (not j or not asym):
                silent.extend(sum(counts[:j]) + s for s in silence)
        cfg = dict(form=dict(kind='binary' if order == 'AABB' else 'rondeau',
                             order=list(order), counts=counts),
                   text=(' ' if pickup else ' | ').join(blocks), meter=meter,
                   silent=silent, passes=passes, key='C', school='continuo',
                   instrument='viol', style='air', timing='auto', bpm=97,
                   closing='key', florid=1, tries=4)
        return name, cfg, pickup

    yield case('silent', silence=[2])
    yield case('held', hold)
    yield case('held-two', longer)
    yield case('upbeat-silent', *pickup, pickup=1, silence=[1])
    yield case('ordinary')
    yield case('upbeat', *pickup, pickup=1)
    yield case('upbeat-rest', *pickup, pickup=1, silence=[0])
    yield case('whole-rest', silence=[0, 1])
    yield case('weak-rest', silence=[3])
    yield case('later-rest', silence=[4])
    yield case('compound', *compound, meter='6/8')
    yield case('held-to-bar', 'C3*8 | A2*2 D3*2 | G2*2 C3*2')
    yield case('multipart', 'C3*4 | F3:5-6*4 | A2*2 D3*2 | G2*2 C3*2')
    yield case('changed-mask', silence=[2], asym=True)
    yield case('refrain', hold, order='ABACA')
    yield case('multiple-rests', silence=[2, 4])
    yield case('two-passes', hold, passes=2)
    yield case('two-pickups', *pickup, pickup=1, passes=2)
    yield case('mixed', hold, silence=[2])
    yield case('stream', longer)


def expected(c, pickup):
    """Independent oracle using exact duration tokens, including every rest."""
    width = 4 * Fraction(c['meter'])
    words = c['text'].replace('|', ' ').split()
    result = []
    for turn in range(c['passes']):
        event = 0
        for count in c['form']['counts']:
            t = width - pickup if pickup else Fraction(0)
            for _ in range(count):
                symbol, duration = words[event].split('*')
                d = Fraction(duration)
                parts = symbol.count('-') + 1
                if event not in c['silent']:
                    for k in range(parts):
                        result.append((turn*len(words) + event, k, (t + d*k/parts)//width))
                t += d
                event += 1
            assert t % width == (width - pickup) % width
        assert event == len(words)
    return result


def issue(api, cfg, trial):
    """Instrument just the issued projection. SECOND may preflight other hands."""
    import bow_bars
    player = api['string_player']
    project = player.project
    accepted = []

    def observe(c, result, kind, prior, **options):
        # Keep a continuation begun on the old clock on that clock throughout.
        use = trial and (not prior or prior.get('writtenBowBars') == 1)
        width = float(4 * Fraction(c['meter']))
        score = player.figures.read(c['text'], c['key'], width)
        each = len(score['events'])
        parts = defaultdict(list)
        for index, slot in enumerate(score['slots']):
            parts[slot.event].append((index, slot))
        attempts = []

        class Observed(player.Returns):
            def __init__(self, *args):
                super().__init__(*args)
                attempts.append(self)
                self.bars = []

            def plan(self, grip, prev, s, *args):
                if use:
                    target = bow_bars.onset_bar(self.section, s, parts, each, width)
                    # Test adapter only. Cancel the old increment for a downbeat
                    # so the existing comparison runs with the proposed number.
                    self.bar = target - int(s.beat == 0)
                choice = super().plan(grip, prev, s, *args)
                if use:
                    assert self.bar == target
                self.bars.append(self.bar)
                return choice

        with patch.object(player, 'Returns', Observed):
            hand = project(c, result, kind, prior, **options)
        memory, = [m for m in attempts if m.archive is hand['returns']]
        for section in result['trace']['sections']:
            records = [(g, bar) for g, bar in zip(result['trace']['grips'], memory.bars, strict=True)
                       if section['first'] <= g['event'] < section['stop']]
            echoed = [bar for g, bar in records if g['echo']]
            assert len(echoed) == section['bowReturn']['answered']
            assert all(bar == section['bowReturn']['answerBar'] for bar in echoed)
        if use:
            hand['writtenBowBars'] = 1
        accepted.append(memory.bars)
        return hand

    with patch.object(player, 'project', observe):
        result = json.loads(api['realize'](json.dumps(cfg)))
    assert 'error' not in result, (cfg['seed'], result.get('error'))
    assert result['seed'] == cfg['seed']
    assert result['sha256'] == player.fingerprint([result[k] for k in ('notes', 'bass', 'length')])
    after = result['join29']['after']
    assert after['digest'] == player.fingerprint(after['body'])
    grips = result['trace']['grips']
    assert len(accepted) == 1 and len(grips) == len(accepted[0])
    return result, [(g['event'], g['part'], bar)
                    for g, bar in zip(grips, accepted[0], strict=True)]


def compare(api, cfg, pickup):
    old, earlier = issue(api, cfg, False)
    new, actual = issue(api, cfg, True)
    target = expected(cfg, pickup)
    assert actual == target, (cfg['seed'], actual, target)
    assert [p[:2] for p in earlier] == [p[:2] for p in actual]
    for key in ('bass', 'length', 'join29'):
        assert old[key] == new[key]
    assert old['trace']['proposalSHA256'] == new['trace']['proposalSHA256']
    for a, b in zip(old['trace']['sections'], new['trace']['sections'], strict=True):
        assert {k:v for k,v in a.items() if k != 'bowReturn'} == {
            k:v for k,v in b.items() if k != 'bowReturn'}
    errors = sum(a != b for a,b in zip(earlier, actual, strict=True))
    if not errors:
        assert old == new
    before, after = [out['trace']['grips'] for out in (old, new)]
    stop = cfg['form']['counts'][0]
    assert [g for g in before if g['event'] < stop] == [g for g in after if g['event'] < stop]
    delta = [b['event'] for a,b in zip(before, after, strict=True) if a['echo'] != b['echo']]
    def shape(out):
        return [(m, a, b) for m, a, b, tag in out['notes']]
    changed = old['notes'] != new['notes']
    if changed:
        print('Changed echo events', delta, 'note counts', len(old['notes']),len(new['notes']))
    return dict(grips=len(actual), wrong=errors, echoes=len(delta),
                changed=int(changed), tagsOnly=int(changed and shape(old) == shape(new)))


def stream(api, cfg, pickup):
    n = sum(cfg['form']['counts'])
    head = ' '.join(cfg['text'].replace('|', ' ').split()[:2])
    opened = dict(cfg, finish=head, continuation=dict(after=None, keep=n))
    for use in (False, True):
        first, bars = issue(api, opened, use)
        state = first['join29']['after']
        hand = state['body']['stringHand']
        assert ('writtenBowBars' in hand) == use
        assert [r['bar'] for r in hand['returns']['A']] == (
            [0, 2, 3, 3] if use else [0, 0, 1, 1])
        follow = dict(cfg, continuation=dict(after=state, keep=None))
        second, replay = issue(api, follow, True)
        assert second['join29']['before'] == state['digest']
        assert replay == bars
        if use:
            assert replay == expected(cfg, pickup)
        else:
            assert (second, replay) == issue(api, follow, False)
        hand['returns']['A'][0]['bar'] += 1
        assert 'error' in json.loads(api['realize'](json.dumps(follow)))


def main():
    for key, value in dict(FLAGS, HANDOFF=1, PASSAGGI=0, SUSTAIN=0).items():
        os.environ['CONTINUONET_'+key] = str(value)
    import preview, form_test
    files, info = preview.snapshot()
    assert info['checkpoint'] == PIN
    with patch.object(preview, 'snapshot', return_value=(files, info)):
        api = form_test.bridge('viol')
    print('R120', PIN[:12], info['session'], flush=True)
    totals = Counter()
    for seed, (name, cfg, pickup) in enumerate(exercises(), 73680):
        cfg['seed'] = seed
        row = compare(api, cfg, pickup)
        totals.update(row)
        totals.update(cases=1, affected=bool(row['wrong']))
        print(seed, name, row, flush=True)
        if name == 'stream':
            stream(api, cfg, pickup)
    assert seed == 73699 and 0 < totals['affected'] < 20 and totals['echoes'] and totals['changed']
    print('Totals', dict(totals))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()

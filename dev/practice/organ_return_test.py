"""Matched-history organ checks against the sealed reader, site scheduler and recorded pipes."""
import copy
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import form_test as forms


def intervention(api, config):
    """Same repeat count, age, pitch, hand, clock and seed. Change prior divided span only."""
    remember = api['_remember']

    def changed(after, archive, name, following, score, terminal):
        hand = remember(after, archive, name, following, score, terminal)
        if 'form106' in hand['body']:
            hand = copy.deepcopy(hand)
            for memory in (hand['body']['form106'], hand['body']['strains']['heard'][following]):
                memory['past'][-1][2] = 250
            hand['digest'] = api['fingerprint'](hand['body'])
        return hand

    api['_remember'] = changed
    try:
        return forms.run(api, config)
    finally:
        api['_remember'] = remember


def check(api, name, case, expected):
    import organ_return as organ
    native = organ.register
    witness = []

    def inspect(notes, join, prior, origin, protected=False):
        untouched = copy.deepcopy(notes)
        report = native(notes, join, prior, origin, protected=protected)
        witness.append(copy.deepcopy(join['after']['body']['physical']))
        if not report or not report['added']:
            assert notes == untouched
            return report
        assert prior and prior['body']['form106']['past'][-1] == report['previous']
        assert not protected
        assert all(a[:3] == b[:3] for a,b in zip(notes, untouched, strict=True))
        assert not any(n[3] for n in untouched)
        # All moved contacts have an actual track-2 assignment. All overlapping
        # right-hand voices share the manual, including keys tied over a bass.
        right = organ._right(notes, join['after']['body'], origin)
        bright = [n for n in notes if n[3]]
        assert report['added'] == len(bright)
        lo, hi = min(n[1] for n in bright), max(n[2] for n in bright)
        assert bright and all(n in right for n in bright)
        assert all(n[3] or n[2] <= lo-.073 or n[1] >= hi+.073 for n in right)
        assert lo-origin >= .073
        assert join['after']['body']['closed'] or any(n[1] >= hi+.073 for n in right)
        # Check refusal at a protected instruction, an ambiguous witness and
        # an existing native rank. No recalculation of the underlying reading.
        for protected, mismatch, registered in [(True,False,False),(False,True,False),(False,False,True)]:
            changed = copy.deepcopy(untouched)
            if mismatch:
                changed[0][1] += .001
            if registered:
                changed[0][3] = 1
            expected = copy.deepcopy(changed)
            assert not native(changed,join,prior,origin,protected)['added'] and changed == expected
        return report

    organ.register = inspect
    try:
        normal = forms.run(api, case)
        physical = witness[:]
        witness.clear()
        alternate = intervention(api, case)
        assert physical == witness
    finally:
        organ.register = native
    for a,b in zip(normal['trace']['sections'], alternate['trace']['sections'], strict=True):
        assert all(a[k] == b[k] for k in ('seed','previous','played','pause_ms','midiSHA256'))
        if not a['previous']:
            assert a['organ'] is b['organ'] is None
        else:
            assert b['organ']['previous'][2] == 250 and not b['organ']['added']
    assert normal['length'] == alternate['length'] and normal['bass'] == alternate['bass']
    for r in (normal, alternate):
        assert r['sha256'] == api['fingerprint']([r['notes'], r['bass'], r['length']])
    assert (normal['sha256'] != alternate['sha256']) == bool(expected)
    extra = []
    for base,other in zip(normal['notes'], alternate['notes'], strict=True):
        assert base[:3] == other[:3]
        if base != other:
            assert base[3] == 1 and other[3] == 0
            extra.append(base)
    changes = [s for s in normal['trace']['sections'] if s['organ'] and s['organ']['added']]
    observed = [(s['label'], s['previous'], s['organ']['exit_ms'] is None) for s in changes]
    assert observed == expected, (name, case['seed'], expected, observed)
    assert len(extra) == sum(s['organ']['added'] for s in changes)
    print(name, case['seed'], len(extra), 'added 4-foot attacks',
          [s['organ'] for s in changes], flush=True)
    return normal, extra


def samples(examples):
    """Measure isolated sample energy before the room, release splice and master gain."""
    site = forms.SITE / 'public/labs/continuonet'
    meta = json.loads((site/'instrument.json').read_text())
    assert set(map(int, meta['keys'])) == set(range(35,86))
    @lru_cache(None)
    def pcm(name):
        raw = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',site/'samples'/(name+'.mp3'),
                                       '-f','f32le','-ac','2','-ar','44100','pipe:1'])
        return np.frombuffer(raw,'<f4').reshape(-1,2)
    for row in meta['keys'].values():
        for rank in ('organ8','organ4'):
            name, rate, gain = row[rank]
            pipe = meta['pipes'][name]
            duration = len(pcm(name)) / 44100
            a,b = pipe['loop']
            assert name.startswith(rank+'-') and 0 < a < b <= pipe['edge'] < duration
            assert rate > 0 and np.isfinite(gain) and pipe['tau'] > 0
    print('Verified both ranks for 51 keys and', pcm.cache_info().currsize, 'distinct recorded pipes')
    for name, notes in examples.items():
        levels = []
        for m,on,off,_ in notes:
            if off-on < .52:
                continue
            for rank in ('organ8', 'organ4'):
                sample, rate, gain = meta['keys'][str(m)][rank]
                block = pcm(sample)[round(.10*rate*44100):round(.39*rate*44100)]
                db = 10*np.log10(np.mean(block**2)) + gain
                assert np.isfinite(db) and db > -60
                levels.append(db)
        assert levels
        relative = np.array(levels).reshape(-1,2)
        print(name,len(relative),'sustained notes, median isolated 4 vs 8 dB',
              round(float(np.median(relative[:,1]-relative[:,0])),2))


if __name__ == '__main__':
    api = forms.bridge('organ')
    command = ['node',forms.HERE/'form_test.mjs']
    examples = {}
    # Label, prior statements, ends on the new manual. The earlier Rondeau
    # and Bourrée seeds lost their free groups after the score revision.
    # Keep those unchanged responses alongside the three kinds of switch.
    controls = {
        71102: {'Rondeau': [], 'Pavane': [('B', 1, True)], 'Siciliana': [('B', 1, False)]},
        71103: {'Rondeau': [('A', 2, True)]},
        71222: {'Bourrée': [], 'Corrente': [('A', 1, False)]},
    }
    for seed, names in controls.items():
        context = dict(instrument='organ', seed=seed, modules=api['modules'])
        cases = json.loads(subprocess.check_output([*command,'--context'], input=json.dumps(context),
                                                   cwd=forms.ROOT,text=True))
        readings = {}
        for name, expected in names.items():
            readings[name], extra = check(api, name, cases[name], expected)
            if extra:
                examples[name] = extra
        subprocess.run([*command,'--play'], input=json.dumps(dict(context,readings=readings)),
                       cwd=forms.ROOT,check=True,text=True)
    samples(examples)

"""Issue original pedal controls using the caller's combined R120 practice environment.

With the final MIDDLE.md exports, run
.venv/bin/python -IB dev/practice/balance_panel.py --session 6a1dc5aeab3f
Repeat in a new process with the trial's flags and session prefix. No scoring.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/balance/panel'
sys.path.insert(0, str(HERE))
from handoff_panel import FLAGS, PIN

BASE = dict(FLAGS, HANDOFF=1, SUSTAIN=2, PLACEMENT=1, BOW_BARS=1, STRAIN_PLACEMENT=1)


def exercises():
    # Same notated span per key for an isolated hold and a rearticulated bass.
    # All chord members below are labelled in advance of observing the reader.
    # key, meter, tempo, bars, tonic, predominant, dominant, tonic pitch class
    families = [
        ('C', '4/4', 54, 2, 'C3', 'F3', 'G2:7', 0),
        ('Gm','3/4', 62, 3, 'G2', 'C3', 'D3:#3', 7),
        ('Em','6/8', 82, 2, 'E3', 'A2', 'B2:#3', 4),
        ('Bb','2/2', 74, 4, 'Bb2','Eb3','F3:7', 10),
        ('F', '3/2', 90, 2, 'F3', 'Bb2','C3:7', 5),
    ]
    for j, (key, meter, bpm, count, tonic, sub, dominant, pc) in enumerate(families):
        width = int(4 * Fraction(meter))
        close = [f'{dominant}*{width}', f'{tonic}*{width}']
        subdominant = f'{sub}:53*{width}'
        quality = 3 if key.endswith('m') else 4
        for shape in ('isolated', 'repeated'):
            repeated = shape == 'repeated'
            stop = count if repeated else 1
            notes = [f'{tonic}:53*{count*width//stop}'] * stop
            for level, amount in enumerate((.25, .5, .75, 1.)):
                seed = 73700 + 8*j + 4*int(repeated) + level
                cfg = dict(text=' | '.join(notes+[subdominant]+close), instrument='harpsichord',
                           key=key, meter=meter, passes=1, bpm=bpm, tries=1, seed=seed,
                           timing='micro', closing='key', style='air', school='diruta',
                           florid=amount, silent=[])

                def case(group, first=0, limit=stop, root=pc, **changes):
                    return dict(name=f'{seed}-{group}', group=group, seed=seed,
                                cfg=dict(cfg,**changes), first=first, stop=limit,
                                roles=dict(root=root, third=(root+quality)%12, fifth=(root+7)%12))

                yield case(shape)
                if repeated and amount in (.5, 1.):
                    # IV (iv in minor), approached from tonic and leaving for V.
                    text = ' | '.join([f'{tonic}*{width}'] + [subdominant]*count + close)
                    yield case('non-tonic', 1, 1+count, (pc+5)%12, text=text)
                if amount == 1.:
                    yield case('zero', florid=0.)
                    yield case('organ', instrument='organ')
                    if repeated:
                        yield case('light', light=list(range(stop)))
                    else:
                        yield case('bare', hands=[[0,0,1,'bare']])


def capture(api, test):
    """Verify the prepared hand and keep the issued contacts across a bare mask."""
    import passage_audit as audit
    import figures
    c, start, stop = test['cfg'], test['first'], test['stop']
    written = figures.read(c['text'], c['key'], float(4*Fraction(c['meter'])))
    roles = test['roles']
    for s in written['slots'][start:stop]:
        assert s.b % 12 == roles['root'] and s.text == '53'
        assert set(s.pcs) == set(roles.values()) and s.part == 0
    # The bridge strips a bare bass's right hand after MIDI validation. Keep
    # its input for passage_audit's action-to-finger verification, then match
    # the actual issued subset independently. No second realization is run.
    issued, prepared = {}, []
    mask = api['bare']
    def bare(notes, *args):
        prepared.append(notes)
        return mask(notes, *args)

    def realize(payload):
        with patch.dict(api, bare=bare):
            wire = api['realize'](payload)
        issued.update(json.loads(wire))
        if 'error' in issued or not prepared:
            return wire
        assert test['group'] == 'bare' and len(prepared) == 1
        return json.dumps(dict(issued,notes=prepared[0]))

    result = audit.capture(dict(api, realize=realize), c)
    assert result['played'] == c['seed'] and 73700 <= result['played'] <= 73739
    begin, end = result['bass'][start], result['bass'][stop]
    notes = issued['notes']
    if test['group'] == 'bare':
        assert prepared and start == 0 and stop == 1
        # Only the opening host is masked. A carried right key may first
        # speak at the next bass boundary, whose nominal tick is known.
        boundary = round(960*result['score'][stop][1])
        kept = []
        for r in result['contacts']:
            if r['hand'] == 'R' and r['on'] < end - .01:
                if r['off'] < end + .1:
                    continue
                r = dict(r, on=end, tick=boundary)
            kept.append(r)
        result['contacts'] = kept
        assert [m for m,a,b,_ in notes if begin <= a < end-.01] == [written['events'][0][0]]
    assert [(r['m'],r['on'],r['off']) for r in result['contacts']] == [
        (m,a,b) for m,a,b,_ in notes]
    assert all(0 <= a < b <= issued['length']+1e-8 for m,a,b,_ in notes)
    for r,n in zip(result['contacts'],notes,strict=True):
        r['tag'] = n[3]
    digest = sha256(json.dumps(notes,separators=(',',':')).encode()).hexdigest()
    return dict(test, **result, begin=begin, end=end, length=issued['length'],
                wireSHA256=digest, issued=len(notes))


def main(prefix):
    flags = {k.removeprefix('CONTINUONET_'):v for k,v in os.environ.items()
             if k.startswith('CONTINUONET_') and v.isdigit()}
    if any(flags.get(k) != str(v) for k,v in BASE.items()):
        raise ValueError('Set the complete MIDDLE.md practice environment before running')
    import passage_audit as audit
    api, meta = audit.load(None)
    assert meta['checkpoint'] == PIN
    if prefix and not meta['session'].startswith(prefix):
        raise ValueError('Unexpected practice session '+meta['session'])
    rows = []
    report = dict(**meta, flags=flags, rows=rows)
    OUT.mkdir(exist_ok=True,parents=True)
    path = OUT / (meta['session'][:12]+'.json')
    print(path, meta, flush=True)
    for test in exercises():
        try:
            row = capture(api, test)
        except ValueError as exc:
            row = dict(test,error=str(exc))
        rows.append(row)
        print(row['name'],row.get('error',row.get('issued')),flush=True)
        path.write_text(json.dumps(report,allow_nan=False)+'\n')
    assert len({r['name'] for r in rows}) == len(rows) == 80
    assert {r['seed'] for r in rows} == set(range(73700,73740))
    print('Issued',Counter(r['group'] for r in rows if 'error' not in r),
          'unavailable', [r['name'] for r in rows if 'error' in r])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session',help='Expected practice session prefix')
    main(parser.parse_args().session)

"""Additional controls for written changes, browser playback and joined passages."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from passage_audit import LOCAL, load, request
from passage_joins import stream
from preset_speaking import panel
from speaking_test import preview


def main():
    assert __debug__ and preview.FIGURE
    api, meta = load(None)
    report = dict(**meta, stream=[], catalog=[], browser=[])
    stream(api, dict(request(), seed=71111, closing='key'), report)
    with patch.object(api['figure_support'], 'policy', lambda c, a: nullcontext()):
        control = panel()
    trial = panel()
    for a, b in zip(control['rows'], trial['rows'], strict=True):
        assert a['spec'] == b['spec'] and a['name'] == b['name']
        x, y = a['result'], b['result']
        assert x['left'] == y['left'] and x['played'] == y['played'] == a['spec']['seed']
        if a['name'] == 'Leonarda':
            assert all(x[k] == y[k] for k in ('upper', 'slots', 'bass'))
        elif a['name'] == 'Strozzi':
            assert all(s['figure'] == '_' for s in y['slots'])
            assert all(n['m'] % 12 in (4, 7, 11) for n in y['upper'])
        report['catalog'].append(dict(name=a['name'], seed=a['spec']['seed'], amount=a['spec']['florid'],
                                     sameOpening=x['upper']==y['upper'], sameMIDI=x['midi']==y['midi'],
                                     contacts=y['verified']))
    dest = LOCAL/'figure'/meta['session'][:12]
    results = json.loads((dest/'outline.json').read_text())
    for row in results['rows'][:5]:
        assert row['seed'] == 71111
        files = []
        for port in ('8859', '8854'):
            path = LOCAL/'figure'/port/('pedal-'+str(round(100*row['amount'])))
            r = json.loads(path.with_suffix('.json').read_text())
            assert sha256(path.with_suffix('.wav').read_bytes()).hexdigest() == r['voice']['sha256']
            assert r['config']['seed'] == r['bridge']['seed'] == row['seed']
            files.append(r)
        control, new = files
        assert control['config'] == new['config']
        assert new['session'] == meta['session'] and new['bridge']['sha256'] == row['trial']['hash']
        assert (control['bridge']['sha256'] == new['bridge']['sha256']) == (not row['amount'])
        assert all(m%12 in (2,5,9) for m,_,_,_ in new['notes'])
        assert sum(m==50 for m,_,_,_ in new['notes']) == 5
        a, b = new['bridge']['bass'][5:7]
        assert a == new['cut']
        onset = sorted(m for m,on,off,_ in new['bridge']['notes'] if on < a+.18 and off > a)
        assert onset == [48, 60, 64, 67]
        report['browser'].append(dict(level=row['amount'], arrival=onset, seconds=a,
                                      old=control['cut']))
    (dest/'catalog-and-browser.json').write_text(json.dumps(report,indent=1)+'\n')
    for name in ('Leonarda','Strozzi'):
        rows = [r for r in report['catalog'] if r['name'] == name]
        print(name, len(rows), 'same opening', sum(r['sameOpening'] for r in rows),
              'same full MIDI',sum(r['sameMIDI'] for r in rows))
    print(report['browser'])


if __name__ == '__main__':
    main()

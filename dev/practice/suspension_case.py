"""One native reader request, with a committed prior, no site or practice server.

.venv/bin/python -IB dev/practice/suspension_case.py
Use --capture to rebuild the input and three completed practice readings via the site adapter.
"""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/bow_slur'
INPUT = OUT / 'request.json'
sys.path.insert(0, str(HERE))


def capture():
    os.environ.update(CONTINUONET_ROUND='120', CONTINUONET_SPEAK='2', CONTINUONET_BOW_RHYTHM='1',
                      CONTINUONET_SLUR='0', CONTINUONET_ENTRANCE='0')
    from passage_audit import load
    from viol_time_panel import forms
    api, meta = load(None)
    from suspension import entrance
    reader = api['reader']
    native = reader.chains
    spec = dict(forms(api)['Sarabanda'], seed=71128)
    last = []

    def watch(**kw):
        if kw['seed'] == 94885:
            last.append(deepcopy(kw))
        return native(**kw)

    with patch.object(reader,'chains',watch):
        failure = json.loads(api['realize'](json.dumps(dict(spec,instrument='harpsichord'))))
    assert 'Incompatible entrance guide' in failure['error']
    req, = last
    OUT.mkdir(exist_ok=True,parents=True)
    INPUT.write_text(json.dumps(req))
    for kind in ('harpsichord','viol','organ'):
        evidence = []
        config = dict(spec,instrument=kind)
        with reader._LOCK, entrance(evidence):
            value = json.loads(api['realize'](json.dumps(config)))
        assert 'error' not in value, value.get('error')
        assert [s['seed'] for s in value['trace']['sections']]==[71128,79047,86966,94885]
        assert all(e['suffixUnchanged'] for e in evidence)
        (OUT/f'proof_{kind}.json').write_text(json.dumps([config,value,evidence],indent=1))
        print(kind, len(value['notes']),value['sha256'],flush=True)
    return reader


def test(reader):
    from suspension import entrance
    from r029 import join29
    data = INPUT.read_bytes()
    req = json.loads(data)
    prior = req['continuation']['after']
    join29.state_of(prior)
    print('Input',sha256(data).hexdigest(), 'prior',prior['digest'],flush=True)
    assert req['seed']==94885 and req['projection'] is None
    original = join29.layout
    for seed in range(94885,94889):
        before = dict(deepcopy(req),seed=seed)
        try:
            reader.chains(**before)
        except Exception as exc:
            assert 'Incompatible entrance guide' in str(exc) and 'No compatible entrance grip' in str(exc)
        else:
            raise AssertionError('Expected a declined two-grip entrance')
        evidence = []
        with reader._LOCK, entrance(evidence):
            p = reader.chains(**dict(deepcopy(req),seed=seed))
        assert join29.layout is original
        trace = p['round024']
        hand = trace['join29']
        assert hand['before']==prior['digest'] and hand['after']['body']['closed']
        assert hand['pause_ms']<=80 and hand['keep'] is None
        assert evidence and all(e['suffixUnchanged'] and e['motion'] for e in evidence)
        assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
        assert all(m[-1] is not None for m in p['counterpoint']['required_motion'])
        # The later player can revoice the guide. Check the final rank and
        # the performed notes, including the uninterrupted preparation.
        assert trace['verified']['bass'] and not trace['verified']['misses']
        resolution, = [m for m in p['counterpoint']['required_motion'] if m[:4]==[1,2,11,9]]
        assert resolution in evidence[-1]['motion']
        assert [s['voicing'][resolution[-1]] for s in p['structure'][:3]]==[71,71,69]
        rhs = [n for n in p['fingering']['assignments'] if n['hand']=='R']
        held, = [n for n in rhs if n['pitch']==71 and n['tick']==0 and n['end']==3840]
        home, = [n for n in rhs if n['pitch']==69 and n['tick']==3840]
        print(seed,trace['sha256'],hand['mode'],hand['pause_ms'],held,home,flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--capture',action='store_true')
    args=parser.parse_args()
    if args.capture:
        reader=capture()
    else:
        folder=ROOT/'local/round120/player-4f134d4cd3f6'
        sys.path.insert(0,str(folder))
        os.chdir(folder)
        import reader
    test(reader)

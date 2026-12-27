"""Local UI parity, digest, adapter and invalid-input checks. No published files are written."""
import argparse
from pathlib import Path
import tempfile
from serve import LAB, ROOT, snapshot

BASE = dict(seed=71102, text='A3*3 | G3:6*3 | F3:6*3 | E3:#*3',
            instrument='harpsichord', key='Am', meter=3, bpm=71, tries=4,
            passes=1, finish='A2*3', school='diruta', florid=.75, timing='micro')


def check(site, player):
    lab = site/'public'/LAB.strip('/')
    with tempfile.TemporaryDirectory() as tmp:
        files, adapter, info = snapshot(site, player, Path(tmp), native=(player/"mr06/perform.py").is_file())
        html = (lab/'index.html').read_bytes()
        assert files['plain/index.html'] == html.replace(
            b'<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>', b'')
        for name in ('staff.js','take.js','audio.js','players.js','music.js','figures.js','character.js'):
            assert files.get('plain/'+name, files[name]) == (lab/name).read_bytes(), name
        assert all(k not in files['plain/script.js'] for k in
                   (b'checkpoint.js',b'trial.js',b'workers.dev',b'r22-',b'player-error'))
        assert b'id="checkpoint"' in files['index.html'] and 'sw.js' not in files
        if not adapter:
            if 'checkpoint' in info:
                assert files['player.zip'] == player.with_suffix('.zip').read_bytes()
            else:
                assert files['player.zip'] == (lab/'player.zip').read_bytes()
                assert info['model'] == info['release']
            for name in ('bridge.py','worker.js'):
                src=(lab/name).read_bytes()
                if name=='bridge.py' and 'transportBridge' in info:
                    from sequence import bridge
                    from hashlib import sha256
                    assert sha256(src).hexdigest()==info['bridge']
                    src=bridge(src)
                    assert src.count(b'reader.chains(')==1
                    assert sha256(src).hexdigest()==info['transportBridge']
                assert files[name] == src
        else:
            assert (b'id="r22"' in files['index.html']) == (info['entry'] == 'reader.round022')
            assert info['session'].encode() in files['worker.js']
            assert 'player.zip' not in files and 'bridge.py' not in files
            request = lambda **changes: adapter.request(dict(kind='realize', config={**BASE, **changes}))
            unsupported = request()
            assert unsupported['entry'] == info['entry'] and 'error' in unsupported and 'notes' not in unsupported
            native = dict(school='continuo',florid=1)
            normal = request(**native)
            assert normal['entry'] == info['entry'] and len(normal['bass']) == 5
            bad = request(text='C3*3 G2:?*3', **native)
            assert bad['note'] == 1 and 'notes' not in bad
            assert adapter.request(dict(kind='read', text='A3*3 G3:6*3 F3:?*3', key='Am')) == [True,True,False]
            assert 'error' in request(text='A3*0')
            assert 'error' in request(text='A3*1 '*130, passes=2)
            assert 'error' in request(study=dict(mode='reference', arbitrary='extra'))
            assert 'error' in request(instrument='unsupported')
            assert 'error' in request(hands=[[9,0,1,'solo']])
        print(info['entry'], info['model'][:12], 'passed')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--site', type=Path, default=ROOT.parent/'cbassuarez.github.io')
    cli.add_argument('players', type=Path, nargs='*', default=[ROOT/'player'])
    args = cli.parse_args()
    for player in args.players:
        check(args.site.resolve(),player.resolve())

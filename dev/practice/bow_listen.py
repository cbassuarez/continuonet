"""Join the two verified local player trials at native gain for listening."""
from hashlib import sha256
import json
from pathlib import Path
import wave

ROOT = Path(__file__).resolve().parents[2] / 'local/instrument_practice'


def read(directory, voice):
    file = ROOT/directory/(voice['name']+'.wav')
    assert sha256(file.read_bytes()).hexdigest() == voice['sha256']
    with wave.open(str(file), 'rb') as src:
        assert src.getparams()[:3] == (2, 2, 44100)
        return src.readframes(src.getnframes())


def main():
    older, newer = [json.loads((ROOT/d/'report.json').read_text())
                    for d in ('bow_length', 'bow_slur')]
    assert older['trial'] == newer['control']
    assert older['modules'] == newer['controlModules']
    assert older['checkpoint'] == newer['checkpoint']
    pairs = {}
    for a, b in zip(older['runs'], newer['runs'], strict=True):
        mid = a['trial']['fresh']
        for k in ('notes', 'files', 'config', 'sha', 'proposal', 'bass'):
            assert mid[k] == b['control']['fresh'][k] == b['trial']['fresh'][k]
        assert mid['config'] == a['control']['fresh']['config']
        name = a['exercise']['name']
        assert name == b['exercise']['name']
        before, after = a['control']['voice'], b['trial']['voice']
        x = read('bow_length', before)
        y = read('bow_slur', after)
        assert len(x) == len(y)
        gap = bytes(4*round(.65*44100))
        dest = ROOT/'bow_slur'/(name+'-combined.wav')
        with wave.open(str(dest), 'wb') as out:
            out.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
            out.writeframes(x + gap + y)
        pairs[name] = dict(start=(len(x)+len(gap))/(44100*4), control=before['sha256'],
                           trial=after['sha256'], sha256=sha256(dest.read_bytes()).hexdigest())
    result = dict(control=older['control'], trial=newer['trial'], pairs=pairs)
    (ROOT/'bow_slur'/'pairs.json').write_text(json.dumps(result, indent=2)+'\n')
    for name, value in pairs.items():
        print(name, value['start'], value['sha256'])


if __name__ == '__main__':
    main()

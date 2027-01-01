"""Verify the distribution in isolation. Use Python 3.14 with assertions enabled."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent
CHECK = """
from hashlib import sha256
import os, sys
sys.path.insert(0, os.getcwd())
import reader, keyaudit, substitution15
for fig, count, digest in [
    ('', 29, 'c7d8002f85660db17d43eaff5727e86d8074472d5f20f374c95de38be676101d'),
    (':4-3', 32, '1777c55801f3a4f24208932f15e77d31fea1fc4c9a9e71a8dac9044b99bc3a92'),
]:
    p = reader.chains(f'C3*4 | F3*4 | G3{fig}*4 | C3*4',
                      key='C', meter='4/4', instrument='organ', bpm=84, seed=426)
    data = reader.verified24(p)
    assert p['round024']['model'] == 'R183' and sha256(data).hexdigest() == digest
    notes, tempo, ppq = keyaudit.decode(data)
    assert keyaudit.scan(notes, tempo, ppq)['passed']
    assert substitution15.verify(notes, tempo, ppq, p['fingering']['assignments'])
    events = reader.performance(p)['contacts']
    assert len(events) == count
    def has(pitch, finger, start, stop):
        return any(c['pitch'] == pitch and c['hand'] == 'R' and
                   any(s['finger'] == finger and s['tick'] <= start and s['end'] >= stop
                       for s in c['physical']['segments']) for c in events)
    assert has(59, 1, (10 if fig else 8) * ppq, 12 * ppq)
    if fig:
        assert has(60, 2, 4 * ppq, 10 * ppq)
    print(fig or 'plain', count, digest)
"""


def verify(archive):
    digest = sha256(archive.read_bytes()).hexdigest()
    for name in ('candidate-1.0.1.json', 'candidate.json'):
        spec = json.loads((HERE / name).read_bytes())
        if digest == spec['after_sha256']:
            break
    else:
        raise ValueError('Use the exact R183 player.zip')
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
        manifest = 'r183/manifest.json'
        info = json.loads(z.read(manifest))
        if info['parent_zip'] != spec['parent'] or info['sha256'] != spec['checkpoint']:
            raise ValueError('Wrong comparison parent or checkpoint')
        if sorted(z.namelist()) != sorted([manifest, *info['files']]):
            raise ValueError('Unexpected archive members')
        for name, digest in info['files'].items():
            if sha256(z.read(name)).hexdigest() != digest:
                raise ValueError(name)
        z.extractall(tmp)
        subprocess.run([sys.executable, '-IB', '-c', CHECK], cwd=tmp, check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path)
    verify(cli.parse_args().archive)

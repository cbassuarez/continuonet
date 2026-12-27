"""One process, overlapping clients, fixed work, independently audited expectations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(rows, bridge):
    import reader, play, voice11, grips04
    assert bridge['reader'] is reader and reader.chains is reader.continuo is reader.round023
    def state():
        return (play.perform, voice11.Player.prepare, grips04.choose)
    original = state()
    def submit(row):
        data = dict(row['config'], tries=row['tries'], **row['post_edits'])
        data.setdefault('school', 'continuo')
        msg = json.loads(bridge['realize'](json.dumps(data)))
        target = row['out']
        assert 'error' not in msg, (row['panel'], row['label'], msg['error'])
        assert (msg['seed'],msg['sha256']) == (target['seed'],target['sha256']), row['label']
        assert len(msg['bass']) == target['bass']
        assert abs(msg['length']-target['seconds']) < .000001
        return (msg['sha256'], msg['seed']-data['seed'])
    # Throw inside the proposal context, after the native and gesture layers
    # have both installed their temporary state. Propagation is intentional.
    class Interrupted(Exception):
        pass
    chosen = next(row for row in rows if row['panel']=='modes' and row['label']=='shift')
    generate = reader.respond
    installed = []
    def interrupt(job):
        if voice11.Player.prepare is not original[1]:
            installed.append(True)
            raise Interrupted
        return generate(job)
    with patch.object(reader,'respond',interrupt):
        try:
            reader.chains(**chosen['config'])
        except Interrupted:
            assert installed == [True]
        else:
            raise AssertionError('Missing injected interruption')
    assert original == state()
    submit(chosen)
    Random(230593).shuffle(rows)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(submit,rows))
    assert original == state()
    return dict(inputs=len(rows), unique=len(set(x[0] for x in results)),
                seed_offset=Counter(x[1] for x in results), clients=4,
                interruption='restored', unchanged=len(results))


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('player',type=Path)
    arg.add_argument('--bridge',type=Path,default=ROOT.parent/'cbassuarez.github.io/public/labs/continuonet/bridge.py')
    args=arg.parse_args()
    archive=args.player.resolve().with_suffix('.zip')
    source=args.bridge.read_bytes()
    run=json.loads((HERE.parent/'parity.json').read_bytes())
    assert sha256(source).hexdigest()==run['bridge']
    assert sha256(archive.read_bytes()).hexdigest()==run['archive']
    data=json.loads((ROOT/'local/round023/validation'/(run['model'][:12]+'-full-modes.json')).read_bytes())
    assert data['model']==run['model'] and len(data['rows'])==175
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as z:
            z.extractall(tmp)
        root=os.getcwd()
        os.chdir(tmp)
        sys.path.insert(0,tmp)
        try:
            bridge={}
            exec(compile(source,'bridge.py','exec'),bridge)
            info=check(data['rows'],bridge)
        finally:
            sys.path.pop(0)
            os.chdir(root)
    result=dict(model=run['model'],bridge=run['bridge'],**info)
    (HERE/'reuse.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    main()

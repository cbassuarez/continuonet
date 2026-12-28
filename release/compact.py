"""Losslessly pack the inference touch bank in an unsealed release staging tree.

Use install(player) after extracting the parent payload and before sealing the
new manifest. Keep training in the source checkout with its original JSON bank.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

if __package__:
    from . import compact_bank
else:
    import compact_bank


def pack(raw):
    rows = json.loads(raw)
    notes = [note for row in rows for note in row['notes']]
    # Keep source order and numeric types. Column order improves ZIP compression.
    integers = [[r['b'], *r['tones'], r['multi'], r['y'], len(r['notes']),
                 r['ref'][0], *r['ref'][2:]] for r in rows]
    buffer = BytesIO()
    np.savez(buffer, allow_pickle=False, format=compact_bank.FORMAT,
             source_sha256=sha256(raw).hexdigest(),
             x=np.array([r['x'] for r in rows], '<f8').T.copy(),
             timing=np.array([r['timing'] for r in rows], '<f8'),
             dist=np.array([r['dist'] for r in rows], '<f8'),
             d=np.array([r['d'] for r in rows], '<f8'),
             integer=np.array(integers, '<i4').T.copy(),
             source=np.array([r['ref'][1] for r in rows], dtype='U'),
             keys=np.array([[m, h] for m, _, _, h in notes], '<i4'),
             spans=np.array([[a, b] for _, a, b, _ in notes], '<f8').T.copy())
    packed = buffer.getvalue()
    restored = list(compact_bank.rows(BytesIO(packed)))
    if json.dumps(restored, separators=(',', ':'), allow_nan=False).encode() != raw:
        raise ValueError('Touch bank did not round-trip byte for byte')
    return packed, len(rows), len(notes)


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected exactly one occurrence of {old!r}')
    return text.replace(old, new)


def disable(text, signature, following):
    """Remove the fitting routine, including writes to release weights."""
    begin = text.index(signature) + len(signature)
    end = text.index(following, begin)
    return text[:begin] + "\n    raise RuntimeError('Inference-only player. Train in the source checkout.')\n\n" + text[end:]


def install(player: Path):
    """Modify only an isolated, extracted staging directory. Return build metadata."""
    player = Path(player)
    if player.is_symlink():
        raise ValueError('Expected a staging directory, not a symlink')
    player = player.resolve()
    if (not player.is_dir() or (player / '.git').exists()
            or (player.name == 'player' and (player.parent / '.git').exists())
            or any(player.glob('r[0-9][0-9][0-9]/manifest.json'))):
        raise ValueError('Expected an unsealed staging directory')
    source = player / 'models/touches.json'
    bank = player / 'models/touches.npz'
    loader = player / 'compact_bank.py'
    paths = [player / (name + '.py') for name in ('play', 'motion', 'reinforce', 'trajectories')]
    if any(p.resolve() != p or not p.is_file() or p.stat().st_nlink != 1 for p in [source, *paths]):
        raise ValueError('Expected individual regular files inside the staging tree')
    if any(p.exists() or p.is_symlink() for p in (bank, loader)):
        raise ValueError('Refusing to overwrite an existing compact bank or loader')
    play, motion, reinforce, trajectories = [p.read_text() for p in paths]
    load = '    from compact_bank import rows as touch_rows\n'
    play = replace(play, "    for row in json.loads(Path('models/touches.json').read_text()):",
                   load + '    for row in touch_rows():')
    motion = replace(motion, "    source=json.load(open('models/touches.json'))",
                     load + '    source=touch_rows()')
    motion = replace(motion, "    Path('models/motion.json').write_text(json.dumps(report,indent=1))",
                     '    return report  # Inference package: leave the saved calibration intact.')
    reinforce = replace(reinforce, "    for r in json.load(open('models/touches.json')):",
                        load + '    for r in touch_rows():')
    reinforce = disable(reinforce, 'def train(steps=60):', 'def bench(fresh=False):')
    trajectories = disable(trajectories, 'def prepare():', 'def load(pieces):')
    changes = dict(zip(paths, (play, motion, reinforce, trajectories), strict=True))
    for path in player.rglob('*.py'):
        text = changes[path] if path in changes else path.read_text()
        if 'touches.json' in text:
            raise ValueError(f'Unhandled touch bank reference in {path.name}')
    raw = source.read_bytes()
    packed, windows, notes = pack(raw)
    with TemporaryDirectory(dir=player) as tmp:
        files = {bank: packed, loader: Path(compact_bank.__file__).read_bytes(),
                 **{path: text.encode() for path, text in changes.items()}}
        for path, payload in files.items():
            if path.suffix == '.py':
                compile(payload, str(path), 'exec')
            (Path(tmp) / path.name).write_bytes(payload)
        for path in files:
            (Path(tmp) / path.name).replace(path)
        source.unlink()
    return dict(format=compact_bank.FORMAT, rows=windows, notes=notes, source_bytes=len(raw),
                source_sha256=sha256(raw).hexdigest(), packed_bytes=len(packed),
                packed_sha256=sha256(packed).hexdigest())

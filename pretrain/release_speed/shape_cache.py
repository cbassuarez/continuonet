"""Stage exact, bounded integer-contour classification caches for the release."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

SIGNATURES = {
    'ornament11.py': ('family', 'steps', '3fe58367e8c0103294feef1f978e127d5e189506bf6ce99a5f59083dd09b0cdd'),
    'inflect13.py': ('run', 'path', '961cc4cfa592f4e7ce1bbcac365fc8babe0bada9cdeddb2a67747930360343b1'),
}


def install(player: Path):
    """Apply only to an unsealed release staging folder after compact.install."""
    player = Path(player)
    if (player.is_symlink() or not (player / 'compact_bank.py').is_file()
            or (player / '.git').exists() or any(player.glob('r[0-9][0-9][0-9]/manifest.json'))):
        raise ValueError('Expected an unsealed compact staging tree')
    changes = {}
    for name, (fn, arg, expected) in SIGNATURES.items():
        path = player / name
        if path.is_symlink() or path.stat().st_nlink != 1:
            raise ValueError('Expected isolated staging files')
        original = path.read_bytes()
        if sha256(original).hexdigest() != expected:
            raise ValueError('Review changes to ' + name)
        before = f'def {fn}({arg}):'
        after = f"""{before}
    # Only immutable integer contours identify these labels. No score, listener
    # feedback, timing, decisions, or mutable result is stored here.
    key = tuple({arg})
    if len(key) <= 32 and all(type(k) is int for k in key):
        return _cached_{fn}(key)
    return _cached_{fn}.__wrapped__(key)


@lru_cache(maxsize=512)
def _cached_{fn}({arg}):"""
        text = original.decode()
        if text.count(before) != 1:
            raise ValueError('Unrecognized classifier in ' + name)
        changes[name] = text.replace(before, after)
        compile(changes[name], name, 'exec')
    with TemporaryDirectory(dir=player) as tmp:
        for name, text in changes.items():
            (Path(tmp) / name).write_text(text)
        for name in changes:
            (Path(tmp) / name).replace(player / name)

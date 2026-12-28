"""Apply a stateless, exact trill-prefix test to a compact release staging tree."""
from hashlib import sha256
from pathlib import Path

EXPECTED = '3fe58367e8c0103294feef1f978e127d5e189506bf6ce99a5f59083dd09b0cdd'
ORIGINAL = """    rep=max((j for j in range(2,len(s)+1) if all(a==b for a,b in zip(s[:j],s[2:j]))),default=0)
    if rep>=4 and abs(s[1]-s[0])==1:return 'trill'"""
REPLACEMENT = """    # Every qualifying prefix of length >= 4 must satisfy the first two
    # comparisons, and those alone already qualify the length-four prefix.
    if len(s)>=4 and s[0]==s[2] and s[1]==s[3] and abs(s[1]-s[0])==1:return 'trill'"""


def install(player: Path):
    """Review and re-pin if the source implementation changes."""
    player = Path(player)
    path = player / 'ornament11.py'
    if (player.is_symlink() or (player / '.git').exists() or not (player / 'compact_bank.py').is_file()
            or any(player.glob('r[0-9][0-9][0-9]/manifest.json'))
            or path.is_symlink() or path.stat().st_nlink != 1):
        raise ValueError('Expected an isolated, unsealed compact staging tree')
    data = path.read_bytes()
    if sha256(data).hexdigest() != EXPECTED or data.count(ORIGINAL.encode()) != 1:
        raise ValueError('Review changes to ornament11.family')
    changed = data.replace(ORIGINAL.encode(), REPLACEMENT.encode())
    compile(changed, path.name, 'exec')
    path.write_bytes(changed)

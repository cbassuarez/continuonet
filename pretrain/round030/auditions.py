"""Keep all 117 earlier musical readings including the scheduled joins."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round029 import auditions as earlier


def material(player):
    earlier.prior.takes.main(player,report=HERE,extra=earlier.prior.extra)
    earlier.add(player,directory=HERE)
    book=json.loads((HERE/'takes.json').read_bytes())['cases']
    previous=json.loads((HERE.parent/'round029/takes.json').read_bytes())['cases']
    assert set(book)==set(previous)
    for k,t in previous.items():
        assert book[k]['sha256']==t['sha256'] and book[k].get('schedule')==t.get('schedule')


if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    material(player)

"""Run the previous 397 cases, verifying the same authorized timing changes."""
from pathlib import Path
import sys,json
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from round052 import regression as suite
if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    suite.memory.returns=suite.prior.returns
    with patch.object(suite.memory,'D',D),patch.object(suite.prior,'returns',suite.memory.exercise):
        suite.check(player,D)
    load=lambda base:json.loads((base/'checks.json').read_bytes())
    old,new=load(D.parent/'round052'),load(D)
    for k in ('panels','timing','returns'):assert old[k]==new[k],k

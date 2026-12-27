"""Reuse R042's independent seeds, including the post-interruption memory test."""
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from round042 import regression as suite

if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    dest=Path(__file__).resolve().parent.parent/player.parent.name
    suite.returns=suite.prior.returns
    with patch.object(suite,'D',dest),patch.object(suite.prior,'returns',suite.exercise):
        suite.suite.check(player,dest)

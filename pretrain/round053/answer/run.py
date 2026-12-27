"""Repeat the locked R052 input set on the new archive."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'cadence'))
import check,summary
P=check.ROOT/'local/round053/player-6dcb41c88097'
PIN='1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525'
if __name__=='__main__':
    check.main(P,D,53,PIN)
    summary.summarize(D)

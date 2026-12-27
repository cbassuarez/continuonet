"""Verify R055 and the R054 comparisons beside it."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from round054.receipt import check
if __name__=='__main__':check(D)

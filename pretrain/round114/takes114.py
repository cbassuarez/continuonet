"""Different unmarked grounds with long passages, plus a matched plain case."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'round113'))
from takes113 import make,examples,cases

def review():
    for panel,label,seed in [('conditioned','moving',742664),('conditioned','cadence',744650),
                            ('new','compound',742120),('new','answer',744110)]:
        c,=[q for _,q in cases(panel)if q['seed']==seed]
        yield panel,label,c
    yield 'selected','control',dict(examples())['control']

if __name__=='__main__':make(sys.argv[1],'114',list(review()))

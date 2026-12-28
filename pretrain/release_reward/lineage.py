"""Compare relative written bass and duration to the original residual train and development banks."""
import ast
import argparse
from pathlib import Path
import re
from bank import FAMILIES,pilot

def signature(text):
    offsets,beats=[],[]
    for word in text.replace('|',' ').split():
        k,acc,octave=re.match(r'([A-G])([b#]?)(\d)',word).groups()
        offset={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[k] + 12*int(octave)
        offsets.append(offset+{'#':1,'b':-1,'':0}[acc])
        beats.append(float(word.rsplit('*',1)[1]) if '*' in word else 1.)
    return tuple(x-offsets[0] for x in offsets),tuple(d/beats[0] for d in beats)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player',type=Path)
    args=parser.parse_args()
    module=ast.parse((args.player/'reinforce.py').read_bytes())
    banks={}
    for stmt in module.body:
        if isinstance(stmt,ast.Assign) and stmt.targets[0].id in ('TRAIN','DEV'):
            banks[stmt.targets[0].id]=[signature(ast.literal_eval(x.args[1])) for x in stmt.value.elts]
    assert len(banks['TRAIN'])==10 and len(banks['DEV'])==3
    held={signature(f[-1]) for f in FAMILIES}
    assert len(held)==len(FAMILIES)==12
    for other in [banks['TRAIN'],banks['DEV'],[signature(pilot()['text'])]]:
        assert not held.intersection(other)
    print('12 distinct full pitch-interval and relative-duration profiles, no matching train/dev/pilot profiles')

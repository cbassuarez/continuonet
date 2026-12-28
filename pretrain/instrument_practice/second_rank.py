"""Relative cost of a second course. Inputs are known before the first attack."""
from functools import lru_cache
import json
from pathlib import Path
from hands import frame, hand_release

CURRENT=('crossIn','inTravel','inSeat','inReach','onOpen','upperOpen','time','press','joinIn')
NAMES=CURRENT+('crossOut','outTravel','outSeat','outReach','spare','joinOut','shortNext','exitOpen')


def _arc(a,b):
    return .016*abs(sum(c for c,f in a)/len(a)-sum(c for c,f in b)/len(b))


def features(before,double,after,seconds,following,connected):
    low=double[:1]
    # Compare changing bow plane and hand against the same lower stopping.
    def motion(a,b,c,d):
        arc=_arc(a,b)-_arc(c,d)
        shift=hand_release('viol',a,b)-hand_release('viol',c,d)
        return 100*arc,50*shift
    enter,move=motion(before,double,before,low)
    leave,exit_move=motion(double,after,low,after)
    def possible_slur(a,b):
        return float(connected and a[0][0]==b[0][0] and 0<abs(a[0][1]-b[0][1])<=3)
    x,y=(f for c,f in double)
    seat=float(not x and y>0)
    stretch=frame(double)-frame(low)
    return (enter/seconds,move/seconds,seat/seconds,stretch/seconds,float(not x),float(not y),
            1/seconds,float(y>0)/seconds,possible_slur(before,low)*int(seconds<=.65),
            leave/following,exit_move/following,seat/following,stretch/following,
            float(bool(x) and not y)/following,possible_slur(low,after)*int(max(seconds,following)<=.65),
            1/following,float(after[0][1]==0))


@lru_cache(None)
def model():
    data=json.loads(Path(__file__).with_name('second_weights.json').read_text())
    if tuple(data['names'])!=NAMES or len(data['weights'])!=len(NAMES):
        raise ValueError('Unexpected viol transition features')
    return data['weights'] if data['retained'] else None


def rank(weights,x):
    return sum(a*b for a,b in zip(weights,x,strict=True))

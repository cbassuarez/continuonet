"""Causal post-bass gate measurement. Integer microseconds. No playing commands."""
from functools import lru_cache
from itertools import combinations
from math import log2,exp,isfinite
import json
from pathlib import Path

BINS=('0_to_20','20_to_40','40_to_60','60_to_120','none_by_120')
CLOCK=('log_quarter','from_length','to_length','from_accent','to_accent','register','bass_step','repeat','large')
RELEASE=('lead','early_clear','pressure','bass_release','bass_held','previous_seen','previous_lag',
         'recent_mean','recent_late','recent_empty')
GRIP=('count','width','height','size_75','last_attack','recent_activity','common','shape_distance','cannot_stack')
PHRASE=('resolution','after_resolution','motif','terminal')
NAMES=CLOCK+RELEASE+GRIP+PHRASE


def phase(plan):
    """Only score information. Each row describes one written bass event."""
    def closes(i):
        if i<=0 or not plan[i-1]['connected']:
            return False
        u,v=plan[i-1:i+1]
        return ((u['b']-v['b'])%12==7 and u['end_family'] in ('53','7') and v['family']=='53'
                and (u['b']+4)%12 in u['end_pcs'])
    ids=[(v['b'],v['d'],v['figures']) for v in plan]
    def starts(i):
        if i+3>len(ids) or not all(r['connected'] for r in plan[i:i+2]):
            return False
        for j in range(i-2):
            if (ids[j:j+3]==ids[i:i+3] and all(r['connected'] for r in plan[j:j+2])
                    and (j==0 or not plan[j-1]['connected'] or not plan[i-1]['connected'] or ids[i-1]!=ids[j-1])):
                return True
        return False
    return [(int(closes(i)),int(closes(i-1) and plan[i-1]['connected']),
             int(starts(i)),int(i==len(ids)-1)) for i in range(len(plan))]


@lru_cache(maxsize=2048)
def stacks(bass,pcs):
    """Conservative geometry only. These are not fingered assignments."""
    pool=[m for m in range(max(48,bass+3),85) if m%12 in pcs]
    return [k for k in combinations(pool,3) if len({m%12 for m in k})==3 and k[-1]-k[0]<=12]


def first(upper,bass,cut):
    """Outcome only. Never evaluate this on the current event when constructing features."""
    return min((a-cut for m,a,b in upper if m>bass and cut<=a<=cut+120000),default=None)


def category(wait):
    if wait is None:
        return 4
    if not 0<=wait<=120000:
        raise ValueError('Use a nonnegative wait through 120 ms or None')
    return int(wait>=20000)+int(wait>=40000)+int(wait>=60000)


def before(plan,stages,i,anchors,contacts):
    """One current bass attack must be known. No future attack or future release as input.

    anchors are pairs of (on_us, off_us) or None. Only completed or current starts are used.
    contacts are non-bass (pitch, on_us, off_us) triples. A held key's exact end is ignored.
    """
    if not 1<=i<len(plan):
        raise ValueError('Expected a transition')
    if anchors[i-1] is None or anchors[i] is None:
        return None,'unlinked'
    left,right=plan[i-1:i+1]
    if not left['connected']:
        return None,'score_break'
    start,off=anchors[i-1]
    cut=anchors[i][0]
    period=cut-start
    if not 240000<=period<=4000000:
        return None,'pace'
    prior=[(m,a,min(cut+1,b)) for m,a,b in contacts if a<cut]
    keys=[n for n in prior if n[0]>left['b']]
    grip=sorted(m for m,a,b in keys if a<=start+120000<b)
    if (not 1<=len(grip)<=5 or len(set(grip))!=len(grip) or grip[-1]-grip[0]>16):
        return None,'upper_posture'
    if any(a>=cut-75000 for m,a,b in keys):
        return None,'anticipation'
    finish=max(b for m,a,b in keys)
    if finish>cut:
        return None,'still_down'
    lead=cut-finish
    if lead>=250000:
        return None,'already_clear'
    history=[]
    for h in range(i-1,max(-1,i-5),-1):
        if anchors[h] is None or not plan[h]['connected'] or anchors[h][0]+120000>=cut:
            break
        t=first(prior,plan[h]['b'],anchors[h][0])
        history.append(t if t is not None else 150000)
    l=max(0,cut-off)
    clock=(log2(period/(left['d']*1000000)),log2(left['d']),log2(right['d']),left['accent'],right['accent'],
           right['b'],abs(right['b']-left['b']),right['b']==left['b'],abs(right['b']-left['b'])>=5)
    release=(lead/1000,lead>=90000,lead<45000,min(1,l/period),off>cut,len(history),
             (history[0] if history else 0)/1000,sum(history)/max(1,len(history))/1000,
             sum(20000<=t<60000 for t in history),history.count(150000))
    options=stacks(right['b'],tuple(sorted(set(right['pcs']))))
    distance=min((max(abs(g[0]-grip[0]),abs(g[-1]-grip[-1])) for g in options),default=0)
    hand=(len(grip),grip[-1]-grip[0],sum(grip)/len(grip),sum(a<=cut-75000<b for m,a,b in keys),
          min(2,(cut-max(a for m,a,b in keys))/period),sum(start<=a<cut for m,a,b in keys),
          sum(m%12 in right['pcs'] for m in grip),distance,not options)
    vec=clock+release+hand+tuple(stages[i])
    assert len(vec)==len(NAMES) and all(isfinite(x) for x in vec)
    return vec,None


@lru_cache(1)
def load():
    data=json.loads(Path(__file__).with_name('weights.json').read_bytes())
    if data['features']!=list(NAMES) or data['bins']!=list(BINS):
        raise ValueError('Unknown schema')
    return data


def probabilities(x,params):
    if len(x)!=len(NAMES) or not all(isfinite(v) for v in x):
        raise ValueError('Invalid observed features')
    z=[1.]+[min(4,max(-4,(x[k]-u)/s)) for k,u,s in zip(params['cols'],params['mean'],params['scale'],strict=True)]
    logits=[0.]+[sum(a*b for a,b in zip(row,z,strict=True)) for row in params['weights']]
    p=[exp(v-max(logits)) for v in logits]
    return [v/sum(p) for v in p]


def estimate(plan,i,anchors,contacts,model='history'):
    x,reason=before(plan,phase(plan),i,anchors,contacts)
    if x is None:
        return dict(supported=False,reason=reason)
    w=load()
    p=probabilities(x,w['models'][model])
    return dict(supported=True,enabled=False,lead_ms=x[len(CLOCK)],probability=dict(zip(BINS,p)),
                wait20_60=p[1]+p[2])

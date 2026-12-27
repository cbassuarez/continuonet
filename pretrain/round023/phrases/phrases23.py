"""Interior written-bass evidence for R022's existing landings argument. Pure stdlib."""
from math import exp, isclose, isfinite, log2
import re

# BEGIN-FIT
WEIGHTS = (-3.506241930979079, 0.39372347130536683, -0.46616175508002955, 1.0487836671424124, 0.9433705233327079, 0.10343724317488136, 0.19606586532218978, 1.261127131785302, 1.3984237595534668, -0.9395996557395441, 0.2602616764231753, -0.4178588211224057, -0.7274167116825049, -0.35275139282442536, 0.22643870741921895, 0.9900086704827069, 0.02145093087871047, -1.1790210950965134, -0.5561815454298997, -0.3753616858786819, -0.5630164826181798, 0.2775537708576958, 0.6331024284194936)
GATE = {'enabled': False, 'groups': {'train_work_cv': 26, 'op03': 12, 'test': 5, 'dev': 6, 'bach_en_fr_suites': 12, 'wf_bach_sonatas': 3, 'cpe_bach_keyboard': 32}, 'clock_and_shuffle': True, 'additional_context': True, 'support': True, 'precision': False}
# END-FIT

CLOCK = 7
SHORT = 15


def features(r):
    """All times in quarters. No realization features or editorial local keys."""
    a,b = r['bass']
    d,t = r['dur']
    beat,meter = r['beat'],r['meter']
    motion = b-a
    prev,nxt = r['prev'],r['next']
    step = None if nxt is None else nxt-b
    return (1., min(2.,max(-3.,log2(t))), min(2.,max(-2.,log2(t/d))),
            beat == 0, isclose(beat, meter/2), t >= meter/2, t >= meter/4,
            r['prev_figbass']=='6', motion==-1, motion==1, motion==-2, motion==2,
            motion==0, motion in (-7,5), motion in (-5,7),
            r['after']=='rest', step is not None and step%12==0,
            step is not None and 0<abs(step)<=2, step is not None and step%12==5,
            step is not None and abs(step)>=3, prev is not None and (prev-b)%12==0,
            prev is not None and prev-a in (1,2), nxt is not None and r['next_dur']<t)


def probability(r, weights=None):
    w = WEIGHTS if weights is None else weights
    v = features(r)
    z = sum(a*b for a,b in zip(w, v[:len(w)], strict=True))
    return 1./(1.+exp(-z))


def screen(r, boundary=False):
    """Conservative vetoes shared between the edition proxy and a written performance."""
    d,t = r['dur']
    met,beat = r['meter'],r['beat']
    if r['after']=='edge':
        return 'terminal'
    if r['next'] is not None:
        goal = (r['next']-r['bass'][1]) % 12
        if goal == 5:
            return 'direct-tonic'
        if goal in (1,2):
            return 'evaded-or-neighbor'
    if t < max(met/4, .75*d):
        return 'short'
    if not (boundary or r['after']=='rest' or beat==0 or isclose(beat,met/2)):
        return 'weak'
    return None


def third(slot, root):
    value = {int(k):int(v) for k,v in slot['degrees'].items()}.get(3)
    return None if value is None else {3:'v',4:'V'}.get((value-root)%12)


def candidate(slots, i, key, meter, root):
    a,b = slots[i-1:i+1]
    if b['b']%12 != root or a['b']-b['b'] != 1:
        return None
    degree = third(b, root)
    note = dict(event=b['event'], primary=key, degree=degree, family=None,
                probability=None, proposed=False, requested=False)
    def decline(why):
        return dict(note, reason=why)
    if i+1==len(slots):
        return decline('terminal')
    if a['cycle'] != b['cycle']:
        return decline('cross-cycle')
    prev = slots[i-2] if i>=2 else None
    nxt = slots[i+1]
    letters = 'CDEFGAB'
    if (letters.index(a['bass'][0])-letters.index(b['bass'][0]))%7 != 1:
        return decline('spelling')
    if (not degree or b['role'] not in ('53','_') or b['part'] or
            nxt['event']==b['event'] or a['event']==b['event']):
        return decline('ambiguous-arrival')
    if not isclose(a['t']+a['d'],b['t'],abs_tol=1e-7):
        return decline('disconnected')
    deg = {int(k):int(v) for k,v in a['degrees'].items()}
    if deg.get(6) != (root-2)%12:
        return decline('missing-sixth')
    if deg.get(7)==root and deg.get(3)==(root+5)%12:
        note['family']='retained-seventh'
    elif a['role']=='6':
        note['family']='sixth'
    else:
        return decline('unsupported-approach')
    if nxt['b']%12==root and (nxt['role'] not in ('53','_') or third(nxt,root)!=degree):
        return decline('unresolved-repetition')
    if not all(isfinite(v) and v>0 for v in (meter,a['d'],b['d'],nxt['d'])):
        return decline('invalid-time')
    resting = nxt['t'] > b['t']+b['d']+1e-7
    boundary = nxt['cycle']!=b['cycle']
    r = dict(bass=[a['b'],b['b']],dur=[a['d'],b['d']],meter=meter,beat=b['beat'],
             prev=prev['b'] if prev and isclose(prev['t']+prev['d'],a['t'],abs_tol=1e-7) else None,
             next=None if resting else nxt['b'],next_dur=None if resting else nxt['d'],
             prev_figbass='6' if note['family']=='sixth' else None,
             after='rest' if resting else 'note')
    note.update(boundary=boundary, rest=resting)
    veto = screen(r,boundary)
    if veto:
        return decline(veto)
    p = probability(r)
    note.update(probability=p, proposed=p>=.5, requested=p>=.5 and GATE['enabled'])
    return dict(note, reason='below-half' if p<.5 else 'eligible' if GATE['enabled'] else 'held')


def audit(p):
    """JSON-safe trace, independent of seed, hands, performed durations and ornamentation."""
    rows = []
    key = p.get('key')
    slots = p.get('structure') or []
    skip = None
    if p.get('bass_inferred'):
        skip = 'inferred-bass'
    elif not isinstance(key,str) or not re.fullmatch(r'[A-G][#b]?m?',key):
        skip = 'unknown-tonus'
    else:
        root = ('C D EF G A B'.index(key[0])+key.count('#')-key.count('b')+7)%12
        for i in range(1,len(slots)):
            row = candidate(slots,i,key,p['meter'],root)
            if row is not None:
                rows.append(row)
    return dict(landings={r['event']:r['degree'] for r in rows if r['requested']},
                rows=rows,groups=GATE['groups'].copy(),gate=GATE['enabled'],skip=skip)


def predict(p):
    """Pass this sparse mapping through the existing R022 landings interface."""
    return audit(p)['landings']

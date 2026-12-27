"""Publish the final hearing of a verified R022 demonstration inside R024.

The R022 worker keeps its source MR06 record. Run after handle() and before
sealing round024. Never replay a decision or edit an emitted key or finger.
"""
from copy import deepcopy
from hashlib import sha256

import assess10
import choice20
import keyaudit
import legacy06
import meter12
import poly10

PPQ = 960
HEARING = ('voices','strikes','heard_beats','heard13','heard20','late_attack')


def _hearing(p, i, notes):
    line = p['voicelines'][i]
    slot = p['structure'][i]
    start = round(slot['t']*PPQ)
    stop = round((slot['t']+slot['d'])*PPQ)
    right = [(m,a,b) for a,b,m,h in notes if h==2]
    fresh = [(m,a,b) for m,a,b in right if start<=a<stop]
    prior = dict(slot=i, fields={k:deepcopy(line[k]) for k in HEARING if k in line},
                 adjacent_beats=[], through=[])
    # R022 accepts only fresh, distinct guide keys. A return repeats each key
    # exactly once. Never count a carry at the next cut as a new strike.
    line['voices'] = poly10.read(right, slot['voicing'], start, stop)
    attacks = {(m,a) for m,a,_ in fresh}
    line['strikes'] = [[v for v in part if v[:2] in attacks] for part in line['voices']]
    if sorted(v for part in line['strikes'] for v in part)!=sorted((m,a,min(b,stop)) for m,a,b in fresh):
        raise ValueError('R022 roll changed a guide pitch or lost an attack')
    if 'heard13' in line:
        # Each rank is stationary. A repeated key is excluded by voice13.hear.
        line['heard13'] = []
    period = p['trajectory'][slot['event']]['mpb'] / (PPQ*1e6)
    span = (stop-start)*period
    local = [(m,(a-start)*period,(min(b,stop)-start)*period) for m,a,b in fresh]
    if 'late_attack' in line:
        line['late_attack'] = any(m>=48 and b-a>=.03 and max(.16,.25*span)<a<span-min(.08,.12*span)
                                  for m,a,b in local)
    if 'heard20' in line and not line['heard20'].get('masked'):
        # The two ordered sweeps cannot form the four alternating steps
        # required by acord14._chains. Reuse the native gesture detector.
        y,k,g = choice20.detected(local,slot['pcs'],slot['b'],span)
        grip = slot['voicing']
        home = g['keys'][0] if g else grip[-1]
        rank = min(range(len(grip)),key=lambda j:(abs(grip[j]-home),-j))
        line['heard20'] = dict(activity=y,family=k,voice=rank,beats=[],attacks=len(fresh))
    width = round(PPQ*meter12.pulse(p['meter']))
    ticks = [a for _,a,_ in right]
    # The beat containing the last attack can be closed in the following
    # slot. Preserve the existing phase and update only intersecting beats.
    for j,row in enumerate(p['voicelines']):
        for k,beat in enumerate(row.get('heard_beats',())):
            a = beat[0]
            if a>=stop or a+width<=start:
                continue
            pos = meter12.positions(ticks,a,width)
            current = [a,meter12.NAMES[meter12.classify(pos)],pos]
            if beat!=current:
                if j!=i:
                    prior['adjacent_beats'].append(dict(slot=j,index=k,before=beat))
                row['heard_beats'][k] = current
    # Only the last sweep can actually carry. R022 copied the former through
    # value to both halves of a return, even when the first was already up.
    for j,n in enumerate(p['actions']):
        if n['i']==i and n['hand']=='R' and round(n['end']*PPQ)<=stop and n['through']!=n['event']:
            prior['through'].append([j,n['through']])
            n['through'] = n['event']
    return prior


def normalize(p):
    """Refresh the validated export in place. Declines and other modes are unchanged."""
    trace = p['round022']
    details = trace['details']
    if trace['mode'] not in ('up','down','rasgueado') or not details['applied']:
        return p
    data = assess10.encode(p)
    digest = sha256(data).hexdigest()
    if digest!=trace['sha256'] or digest!=details['sha256']:
        raise ValueError('R022 roll changed after the worker verified it')
    if 'prior_mr06' in details:
        if legacy06.encode(p)!=data:
            raise ValueError('Stale normalized export')
        return p
    info = p['mr06']
    if info['sha256']!=details['reference'] or info['midi']!=details['reference']:
        raise ValueError('Unexpected R022 source digest')
    change, = details['changes']
    details['prior_hearing'] = _hearing(p,change['slot'],keyaudit.decode(data)[0])
    details['prior_mr06'] = {k:info[k] for k in ('sha256','midi','checks')}
    info.update(sha256=digest,midi=digest,checks=deepcopy(details['checks']))
    if legacy06.encode(p)!=data:
        raise ValueError('Normalizing evidence altered the verified roll')
    return p

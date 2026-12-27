"""R022. Conditional opening of a fresh three-key grip. Deploy with gesture22.json."""
from hashlib import sha256
from pathlib import Path
import json
import math

LABELS = ('compact', 'up', 'down', 'irregular')
MODES = ('off', 'learned', 'up', 'down', 'rasgueado')
STYLES = ('unspecified', 'chaconne', 'passacaille', 'sicilienne')


def opening(keys, onsets):
    """Keys and seconds in attack order. Closely grouped inner pairs are ambiguous."""
    a, b, c = keys
    x, y, z = onsets
    span = z - x
    if span < .048:
        kind = 'compact'
    elif min(y - x, z - y) < .008:
        kind = 'irregular'
    elif a < b < c:
        kind = 'up'
    elif a > b > c:
        kind = 'down'
    else:
        kind = 'irregular'
    return kind, span, ((y - x) / span if span else .5)


def describe(keys, bass, duration, pulse, strong, previous=None, variant='history'):
    """Seconds per quarter are estimated before this attack, never from this interval."""
    a, b, c = sorted(keys)
    x = [1.]
    if variant != 'fixed':
        x += [math.log2(max(.125, duration)), math.log2(max(.16, pulse)), float(strong)]
    if variant in ('grip', 'history'):
        x += [(a - 60) / 12., (a - bass - 15) / 12., (b - a - 4) / 4., (c - b - 4) / 4.]
    if variant == 'history':
        x += [float(bool(previous) and previous[0] == label) for label in LABELS]
        x += [0. if not previous else min(2.5, previous[1] / .1)]
    return x


def probabilities(row, parameters):
    logits = [sum(v * w for v, w in zip(row, col, strict=True)) for col in parameters]
    y = [math.exp(t - max(logits)) for t in logits]
    return [z / sum(y) for z in y]


def spacing(row, direction, parameters):
    features = row + [float(direction == 'down')]
    span, ratio = [sum(v * w for v, w in zip(features, col, strict=True)) for col in parameters]
    return min(.28, max(.048, span)), min(.85, max(.15, ratio))


def digest(blob):
    return sha256(blob).hexdigest()


def load():
    path = Path(__file__).with_name('gesture22.json')
    data = json.loads(path.read_bytes())
    if data['format'] != 'R022-grip-1' or data['labels'] != list(LABELS):
        raise ValueError('Mismatched R022 gesture parameters')
    return data


def _group(p, slot):
    """A flat, newly struck grip with no conflicting ornament, hold or cadential instruction."""
    s, line = p['structure'][slot], p['voicelines'][slot]
    if line['slot'] != slot:
        raise ValueError('Misaligned slot ledger')
    if s['part'] or s['event'] != slot and s['t'] != p['bass'][s['event']][1]:
        return None, 'internal figure'
    if s['d'] != p['bass'][s['event']][2]:
        return None, 'figure change'
    if any(slot in (c['approach'], c['arrival']) for c in p['cadential']['cadences']):
        return None, 'cadence'
    if line['action'] != 'base' or any(k in line for k in ('grip04','mr04','clausula09','close07',
                                                           'basis34','commit34','step34','held34')):
        return None, 'committed ornament or line'
    start, stop = s['t'], s['t']+s['d']
    right = [(j, a) for j,a in enumerate(p['actions']) if a['hand']=='R'
             and a['on'] < stop and a['end'] > start]
    if len(right) != 3 or any(a['kind'] not in ('spread','place') or a['on'] < start
                              or a['i'] != slot for _,a in right):
        return None, 'requires one fresh grip'
    keys = sorted(a['m'] for _,a in right)
    if (keys != sorted(s['voicing']) or len(set(keys))!=3 or keys[0] < max(48,s['b']+3)
            or keys[-1]-keys[0] > 12 or not {m%12 for m in keys} <= set(s['pcs'])):
        return None, 'pitch or voicing'
    pulse = p['trajectory'][s['event']]['mpb'] * 1e-6
    times = [(a['on'] - start) * pulse for _,a in right]
    if max(times) > .24 or min(a['end']-start for _,a in right)*pulse < max(times)+.032:
        return None, 'late or separated'
    return sorted(j for j,_ in right), ''


def _profile(p, slot, indices, previous, fitted):
    s = p['structure'][slot]
    keys = [p['actions'][j]['m'] for j in indices]
    # Only preceding bass intervals, even though the renderer knows the future tempo map.
    past = p['trajectory'][max(0,s['event']-6):s['event']]
    from statistics import median
    pulse = median(r['mpb'] for r in past)*1e-6 if past else .7
    x = describe(keys,s['b'],s['d'],pulse,s['beat']==0,previous)
    m = fitted['model']
    return dict(probabilities=dict(zip(LABELS,probabilities(x,m['choice']))),
                seconds_ratio={k:spacing(x,k,m['timing']) for k in ('up','down')})


def _proposal(q, slot, indices, mode):
    s = q['structure'][slot]
    t = s['t']
    pulse = q['trajectory'][s['event']]['mpb'] * 1.e-6
    group = sorted((q['actions'][j] for j in indices), key=lambda a:a['m'], reverse=mode!='up')
    # These explicit auditions use a fixed, conspicuous sweep. The fitted timing is held.
    duration = min(s['d'], min(a['end']-t for a in group))*pulse
    if duration < (.82 if mode=='rasgueado' else .44):
        raise ValueError('insufficient time')
    def at(seconds):
        return round((t+seconds/pulse)*960)/960
    for a,seconds in zip(group,(.018,.092,.178),strict=True):
        a['on'] = at(seconds)
    if mode == 'rasgueado':
        for i,a in enumerate(group):
            # A downstroke, a clear release, then a returning upstroke. All releases
            # of the second grip retain the player's original note-offs.
            repeat = dict(a, on=at(.417+(2-i)*.061), kind='return22')
            a['end'] = at(.298+i*.011)
            q['actions'].append(repeat)
    q['actions'].sort(key=lambda a:a['on'])
    q['events'] = [[a['m'],a['on'],a['end']-a['on'],a['bass']] for a in q['actions']]


def _validate(q, source):
    import assess10, keyaudit, legacy06, mr09, substitution15, validate06
    data = assess10.encode(q)
    decoded = keyaudit.decode(data)
    ns, tempo, ppq = decoded
    old, control, _ = keyaudit.decode(source)
    if tempo != control or [n for n in ns if n[3]!=2] != [n for n in old if n[3]!=2]:
        raise ValueError('bass or clock changed')
    witness = substitution15.solve(*decoded)
    if not witness['passed']:
        raise ValueError('continuous fingering')
    q['fingering']['assignments'] = witness['assignments']
    uid = q['mr06']['exercise']
    legacy06._check(q, data, uid, {})
    mr09.verify(q,decoded)
    audit = validate06.validate(uid,q,data,{})
    if audit['motions'].get('hammer_pairs') or audit['motions'].get('no_fingering'):
        raise ValueError('failed keyboard verification')
    return data, {k:audit[k] for k in ('literal','summary','motions','routes','opportunities')}


def apply(p, mode='learned', seed=None, style='unspecified'):
    """Run once inside the isolated R021 MR06 process. Return a new performance.

    Preserve the original mr06 digest and checks as provenance. The final validated
    SHA and observations are in gesture22. A held model changes no contacts.
    """
    import assess10
    from copy import deepcopy
    if not __debug__:
        raise RuntimeError('R021 verification requires Python assertions')
    if mode not in MODES or style not in STYLES:
        raise ValueError('Unsupported R022 gesture mode or style')
    if p.get('instrument') != 'harpsichord' or p.get('mr09',{}).get('policy')!='mr09':
        raise ValueError('Use guarded MR09 harpsichord')
    if 'gesture22' in p:
        raise ValueError('Use the original R021 take')
    source = assess10.encode(p)
    actual = digest(source)
    if p['mr06']['sha256'] != actual:
        raise ValueError('R021 base digest mismatch')
    q = deepcopy(p)
    fitted = load()
    if mode=='learned' and fitted['automatic']:
        raise ValueError('This held checkpoint has no automatic policy')
    log = dict(mode=mode, style=style, seed=p['seed'] if seed is None else seed,
               status={'off':'control','learned':'held'}.get(mode,'explicit demonstration'),
               reference=actual, sha256=actual, applied=0, changes=[], declines=[],
               profiles=[], gates=fitted['gates'], style_active=False)
    if mode!='off':
        for i,s in enumerate(q['structure']):
            indices,reason = _group(q,i)
            if reason:
                log['declines'].append(dict(slot=i,reason=reason))
                continue
            previous = _previous(q, i)
            profile = _profile(q,i,indices,previous,fitted)
            log['profiles'].append(dict(slot=i,**profile))
            if mode=='learned':
                continue
            trial = deepcopy(q)
            try:
                _proposal(trial,i,indices,mode)
                data, checks = _validate(trial,source)
                if data == source:
                    raise ValueError('identical MIDI')
            except (ValueError, RuntimeError, AssertionError, KeyError) as error:
                log['declines'].append(dict(slot=i,reason=type(error).__name__+' '+str(error)[:150]))
                continue
            q = trial
            log.update(applied=1, sha256=digest(data), checks=checks)
            log['changes'].append(dict(slot=i, beat=s['t'], mode=mode,
                pitches=[a['m'] for a in q['actions'] if a['hand']=='R' and a['i']==i]))
            break  # One isolated choice. No future planning is inferred from a post-playback edit.
    q['gesture22'] = log
    return q


def _previous(p, i):
    """Previous executed opening measured on the same physical window as training."""
    import record
    from statistics import median
    _, sec = record.clock(p)
    index = p['structure'][i]['event']
    bass = p['bass']
    for j in range(index-1, max(-1,index-5), -1):
        b,t,*_ = bass[j]
        a, stop = sec(t), sec(bass[j+1][1])
        times = sorted((sec(x['on']), x['m'], sec(x['end'])) for x in p['actions']
                       if not x['bass'] and x['m'] >= max(48,b+3)
                       and a-.06 <= sec(x['on']) <= min(a+.24, stop-.061))
        if len(times) != 3:
            continue
        on,keys,off = zip(*times)
        if len(set(keys))==3 and max(keys)-min(keys)<=12 and min(off)>=on[-1]+.032:
            return opening(keys,on)[:2]
    return None

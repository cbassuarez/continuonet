"""R022. Run only in the parent's one-request MR06 subprocess."""
from hashlib import sha256
from pathlib import Path
import numpy as np

from .movement import movement22 as move
from .travel import try_arm, observation, centre

CADENCE = {'reference':'first', 'cadence':'learned', 'plain':'rules', 'duration':'clock'}
TRAVEL = {'near', 'shift', 'thin', 'breath', 'choose', 'cross'}
GESTURE = {'up', 'down', 'rasgueado'}
MODES = set(CADENCE) | TRAVEL | GESTURE


def options(request):
    if not isinstance(request, dict) or set(request) - {'mode','event','direction','landings','meter','genre'}:
        raise ValueError('Unknown checkpoint setting')
    mode = request.get('mode', 'reference')
    if mode not in MODES:
        raise ValueError('Unknown checkpoint mode')
    if mode in TRAVEL:
        if type(request.get('event')) != int or not 1 <= request['event'] < 256:
            raise ValueError('Mark a new clause after the first bass note')
        if request.get('direction','auto') not in ('auto','up','down'):
            raise ValueError('Choose a register direction')
    return mode


def travel(job, respond, request, mode):
    """A fixed offer per arm. Never give duplicate proposals extra sampling mass."""
    base = respond(job)
    event = request['event']
    data = dict(reference=base['mr06']['sha256'], event=event, attempts={}, selected='reference')
    if event >= len(base['bass']):
        return base, dict(data, reason='No marked join within this reading')
    prior = next(s for s in reversed(base['structure']) if s['event'] == event-1)
    direction = {'auto':1 if centre(prior['voicing']) < 67 else -1, 'up':1, 'down':-1}[request.get('direction','auto')]
    data['direction'] = direction
    near = observation(base,event)
    data['original'] = near
    # Never intervene when the outgoing grip has not been clearly established.
    conditional = mode == 'cross'
    scores = move.predict(base, event, model='current' if conditional else 'recent',
                          quantized=conditional)
    data.update(model='current-int8' if conditional else 'recent-float', probabilities=scores)
    if not scores or near['choice'] == 'unsupported':
        return base, dict(data, reason='No supported posture at this join')
    if near['choice'] != 'near':
        return base, dict(data, reason='The ordinary realization already crosses registers')
    offers = {}
    if mode in ('near', 'choose'):
        offers['near'] = ('near', base, near)
    for arm in (('shift','thin','breath') if mode in ('choose','cross') else () if mode == 'near' else (mode,)):
        try:
            p, row = try_arm(job, respond, base, event, direction, arm)
            data['attempts'][arm] = dict(row, sha256=p['mr06']['sha256'])
            # A grip with two keys and a breath is a breath in the source labels.
            offers.setdefault(row['choice'], (arm, p, row))
        except (ValueError, RuntimeError, AssertionError) as exc:
            data['attempts'][arm] = dict(declined=str(exc)[:180])
    if not offers:
        return base, dict(data, reason='No verified motion for this request')
    kinds = list(offers)
    mass = np.asarray([scores[k] for k in kinds], dtype=float)
    mass /= mass.sum()
    draw = np.random.default_rng([base['seed'], event, 2201])
    name = kinds[draw.choice(len(kinds), p=mass)]
    arm, selected, actual = offers[name]
    return selected, dict(data, selected=arm, actual=actual, conditional=dict(zip(kinds,mass.tolist())))


def handle(packet, respond):
    """Separate experiments. Only one may change the music in each playing."""
    import assess10, keyaudit, mr09, validate06, legacy06
    config = packet['config'].copy()
    request = config.pop('round022', None)
    if request is None:
        return respond(packet)
    mode = options(request)
    job = dict(packet, config=config)
    if (job['placement'] != 'free' or config.get('cadences') != 'mr09'
            or config.get('ninth','score') != 'score' or config.get('lead','original') != 'original'):
        raise ValueError('R022 requires an unmodified free-placement MR09 control')
    if mode in TRAVEL:
        p, details = travel(job, respond, request, mode)
    elif mode in GESTURE:
        from .gesture.gesture22 import apply
        p = apply(respond(job), mode=mode, style=request.get('genre','unspecified'))
        details = p.pop('gesture22')
    else:
        from .cadence.worker import handle as close
        p = close(job, respond, mode=CADENCE[mode], landings=request.get('landings'))
        details = p.pop('r022_cadence')
    # Recheck the exact performance handed back to the reader, including post-fit demonstrations.
    midi = assess10.encode(p)
    digest = sha256(midi).hexdigest()
    if digest != (details['sha256'] if mode in GESTURE else p['mr06']['sha256']):
        raise ValueError('Digest changed during integration')
    uid = p['mr06']['exercise']
    legacy06._check(p,midi,uid,{})
    mr09.verify(p,keyaudit.decode(midi))
    report = validate06.validate(uid,p,midi,{})
    if report['motions'].get('hammer_pairs') or report['motions'].get('no_fingering'):
        raise ValueError('Unverified final contact')
    trace = dict(mode=mode, sha256=digest, changed=digest != details['reference'],
                 details=details, movement=move.trace(p, model='recent', quantized=False),
                 verified=report['literal'], cadences=p['cadential'])
    # The native parent converts 6/8 to three quarters. Keep the original bar signature too.
    if (Path(__file__).parent / 'meter/meter22.py').exists():
        from .meter import meter22
        trace['meter'] = meter22.describe(p)
    p['round022'] = trace
    return p

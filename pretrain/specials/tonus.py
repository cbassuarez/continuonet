"""Keep the primary tonus and the temporary landing on its fifth distinct.

Only installed within the study child. The historical predictor has no power
to change figures, infer a cadence label, or authorize a forbidden parallel.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import replace
from unittest.mock import patch
import math
import cadence9
import decisions
import figures
import play
import voice15
import steps
import fifths
import thirds

LETTERS = 'CDEFGAB'


def descent(a, b):
    return (LETTERS.index(a.bass[0]) - LETTERS.index(b.bass[0])) % 7 == 1


def shape(a, b):
    if a.b - b.b == 1 and descent(a, b):
        if (a.degrees.get(3) == (a.b+4)%12 and a.degrees.get(6) == (a.b+9)%12
                and a.degrees.get(7) == b.b%12):
            return 'retained-seventh'
        if a.role == '6' and a.degrees.get(6) == (b.b-2)%12:
            return 'mi'
        return 'descending-semitone'
    if a.b - b.b == 2 and descent(a, b):
        return 'descending-tone'
    if b.b - a.b == 1:
        return 'ascending-semitone'
    if b.b - a.b == 2:
        return 'ascending-tone'
    if (b.b - a.b) % 12 == 5:
        return 'local-fifth'
    if (b.b - a.b) % 12 == 7:
        return 'from-home'
    return 'other'


def third(s, major):
    """Alter an unwritten third only. A bare 3 is explicit too."""
    if 3 in dict(figures.stack(s.text)) or s.role not in ('53', '_'):
        return s
    pc = (s.b + (4 if major else 3)) % 12
    if s.degrees.get(3) == pc:
        return s
    mark = next((m for m in ('n', '#', 'b') if figures.interval(s.bass, 3, m, s.sig) == pc), None)
    if not mark:
        raise ValueError('Unsupported accidental for the local third')
    symbol = s.text if s.text not in ('0', '_') else ''
    symbol += mark + '3'
    role, pcs, must, deg = figures.decode(s.bass, symbol, s.sig)
    return replace(s, text=symbol, role=role, pcs=pcs, must=must, degrees=deg)


def annotate(sl, score, src, meter, style, requests, original):
    # Requests address zero-based *written bass attacks*, never figure subdivisions.
    home = src['tonic']
    pending = set(requests)
    decisions_here = {}
    changes = []
    for i in range(1, len(sl)):
        a, b = sl[i-1:i+1]
        if b.part or (b.b-home)%12 != 7 or b.role not in ('53', '_'):
            continue
        choice = requests.get(b.event, 'auto')
        pending.discard(b.event)
        if choice not in ('auto', 'V', 'v', 'pass'):
            raise ValueError('Choose V, v, auto, or pass')
        family = shape(a, b)
        end = i+1 == len(sl) or b.cycle != sl[i+1].cycle
        obvious = family in ('mi', 'retained-seventh')
        if choice == 'pass':
            decisions_here[i] = None
            continue
        if choice == 'auto' and (a.b-b.b)%12 == 0:
            # Repeating the local root with the opposite third can begin a
            # continuation. Do not call it a second cadence or infer a sharp.
            decisions_here[i] = None
            continue
        if choice == 'auto' and not (obvious or end):
            # A long V can supply the penultimate harmony of a full close.
            # Keep the parent reading for a direct return or deceptive move.
            if b.d < meter or (sl[i+1].b-home)%12 in (0, 8, 9):
                continue
        explicit = 3 in dict(figures.stack(b.text))
        if explicit and choice in ('V', 'v') and (b.degrees[3]-b.b)%12 != (4 if choice=='V' else 3):
            raise ValueError(f'Event {b.event}: local third conflicts with the written figure')
        # For a genuinely ambiguous interior dominant, leave the key signature alone.
        if choice != 'auto' or obvious or end:
            replacement = third(b, choice != 'v')
            if replacement != b:
                changes.append(dict(slot=i, written=b.text, effective=replacement.text,
                                    reason='specified local third' if choice != 'auto' else 'half close'))
                sl[i] = b = replacement
                score[b.event]['parts'][b.part]['tones'] = list(b.pcs)
        decisions_here[i] = dict(family=family, choice=choice, explicit=explicit)
    if pending:
        raise ValueError(f'Expected a root-position fifth of the home tonus at {sorted(pending)}')

    old_class = cadence9.classify
    old_alter = cadence9.alter
    protected = {i for i, v in decisions_here.items() if v and v['choice']=='v'}

    def classify(line, i, tonic, period, wrap):
        if i in decisions_here:
            info = decisions_here[i]
            if not info:
                return ''
            if info['family'] == 'mi':
                return 'phrygian'
            if info['family'] == 'local-fifth' and line[i-1].degrees.get(3) == (line[i].b-1)%12:
                return 'local'
            return 'half'
        kind = old_class(line, i, tonic, period, wrap)
        # A pitch class alone cannot turn an ascending eleventh-semitone
        # leap, or an alteration of the same letter, into a Phrygian step.
        return '' if kind == 'phrygian' and shape(line[i-1], line[i]) != 'mi' else kind

    def alter(s, major):
        if any(s is sl[i] for i in protected):
            return s
        return old_alter(s, major)

    with patch.object(cadence9, 'classify', classify), patch.object(cadence9, 'alter', alter):
        result = original(sl, score, src, meter, style)
    result['thirds'][:0] = changes
    result['tonus'] = []
    for i, info in decisions_here.items():
        if not info:
            continue
        a, b = sl[i-1:i+1]
        q = (b.degrees[3]-b.b)%12
        route = info['family']
        if route == 'mi' and i >= 2 and sl[i-2].event == a.event and 7 in sl[i-2].degrees:
            route = 'suspended-mi'
        row = dict(**info, route=route, primary=src['key'], home_pc=home, local_pc=b.b%12,
                   degree={3:'v', 4:'V'}.get(q, 'altered'), event=b.event, arrival=i,
                   approach=i-1, at=b.t, third=q)
        # A seventh moving to a sixth shares the same written bass attack.
        first = score[a.event]['d']
        x = fifths.features(b.b-a.b, first, score[b.event]['d'], b.beat, meter, a.role == '6')
        row['marks'] = fifths.predict(x)
        # Expose the early-score diagnostic without using it as permission
        # to change an accidental. Following is written bass, never a played note.
        following = score[b.event]['do']
        context = thirds.features(str(src['key']).endswith('m'), b.b-a.b, first,
                                  score[b.event]['d'], meter, b.beat, a.role=='6', following)
        row['early_minor_diagnostic'] = thirds.probability(context)
        result['tonus'].append(row)
        a.destination = row
        b.landing = row
        if i+1 < len(sl):
            nxt = sl[i+1]
            if (nxt.b-b.b)%12 == 0 and 3 in nxt.degrees:
                nextq = (nxt.degrees[3]-nxt.b)%12
                if nextq != q:
                    row['continuation'] = dict(at=nxt.t, degree={3:'v', 4:'V'}.get(nextq, 'altered'))
    for j, s in enumerate(sl):
        if hasattr(s,'destination') or hasattr(s,'landing') or any(
                0<=k<len(sl) and abs(sl[k].b-s.b)==1 for k in (j-1,j+1)):
            s.check_coverage = True
    return result


def ordered(s, v, intervals):
    return tuple((m-s.b)%12 for m in v) == intervals


def fixed_relation(a, b, u, v):
    if not hasattr(a, 'destination'):
        return True
    family = a.destination['family']
    if family == 'retained-seventh':
        return u[0] == v[0] and u[1] - v[1] in (1, 2) and u[2] - v[2] == 3
    if family == 'mi':
        return any(y == x+2 and y%12 == b.b%12 for x, y in zip(u,v))
    return True


@contextmanager
def install(mode, requests):
    """Scope all adaptations to the fixed-plan player's ordinary grip graph."""
    if mode == 'off':
        if requests:
            raise ValueError('Local choices require an active cadence model')
        yield
        return
    if mode not in ('rules', 'interval', 'learned'):
        raise ValueError('Unknown cadence arm')
    original = cadence9.plan
    vocabulary = decisions.vocabulary
    constraint = decisions.constraint
    protect = play.protect
    excluded = cadence9.excluded
    finger = voice15.Player.finger

    def avoid(s):
        banned = excluded(s)
        if getattr(s, 'destination', {}).get('family') == 'mi' and s.b%12 not in s.must:
            banned = banned | {s.b%12}
        return banned

    def check_contact(self, i):
        finger(self, i)
        s = self.env.sl[i]
        if not getattr(s, 'check_coverage', False):
            return
        # Inspect only this projection and the previously committed held keys.
        # Raising Blocked here uses the normal local rollback, before hear().
        notes = [n for n in self.held + self.kb.notes[self.initial:]
                 if n['hand']=='R' and n['a']<self.b and n['u']>self.a]
        for pc in s.must:
            end, duration = self.a, 0
            for start, stop in sorted((n['a'], min(n['u'], self.b)) for n in notes if n['m']%12 == pc):
                duration += max(0, stop-max(end, start))
                end = max(end, stop)
            if duration*5 < self.b-self.a:
                raise voice15.Blocked(i, dict(reason='weak local figure', pc=pc))


    def plan(sl, score, src, meter, style):
        return annotate(sl, score, src, meter, style, requests, original)

    def choices(s, home, octaves, i, excluded=None):
        vs = vocabulary(s, home, octaves, i, excluded)
        if hasattr(s, 'destination'):
            route = s.destination['family']
            if route == 'mi' and s.b%12 not in s.must:
                vs = tuple(u for u in vs if all((m-s.b)%12 for m in u))
            elif route == 'retained-seventh':
                vs = tuple(u for u in vs if ordered(s, u, (11, 4, 9)))
        if hasattr(s, 'landing') and s.landing['family'] == 'retained-seventh':
            vs = tuple(v for v in vs if ordered(s, v, (0, s.landing['third'], 7)))
        if not vs:
            raise ValueError(f'No legal local voicing at event {s.event}')
        return vs

    def edge(a, b, u, v, following):
        old = constraint(a, b, u, v, following)
        if not fixed_relation(a, b, u, v):
            return math.inf
        if old >= 80 or not (abs(a.b-b.b) == 1 or hasattr(a, 'destination')):
            return old
        influence = 1.
        if mode == 'learned' and hasattr(a, 'destination') and fifths.load()['use_for_weighting']:
            # Modulate only the soft voice preference, never explicit voicing or quality.
            influence = .65 + .7 * (1. - a.destination['marks']['other'])
        return old + influence * steps.cost(a, b, u, v, mode)

    def links(sl, path):
        enter, leave, carry, proof = protect(sl, path)
        for i, (a, b) in enumerate(zip(sl, sl[1:])):
            if not hasattr(a, 'destination'):
                continue
            u, v = path[i:i+2]
            if not fixed_relation(a, b, u, v):
                proof['parallels'].append([i, i+1, 'broken local connection'])
            if a.destination['family'] == 'retained-seventh':
                leave[i].update(u)
                carry[i+1].add(u[0])
                enter[i+1].update(v[1:])
        return enter, leave, carry, proof

    with ExitStack() as scope:
        scope.enter_context(patch.object(cadence9, 'plan', plan))
        scope.enter_context(patch.object(decisions, 'vocabulary', choices))
        scope.enter_context(patch.object(decisions, 'constraint', edge))
        scope.enter_context(patch.object(play, 'protect', links))
        scope.enter_context(patch.object(cadence9, 'excluded', avoid))
        scope.enter_context(patch.object(voice15.Player, 'finger', check_contact))
        yield

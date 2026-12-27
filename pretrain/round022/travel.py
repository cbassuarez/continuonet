"""A single explicitly marked change of register. All proposals use the original player."""
from contextlib import contextmanager


def centre(keys):
    return (min(keys) + max(keys)) / 2


def measure(p, i):
    """Physical observation for the engineering panel. No claim of a phrase boundary."""
    import record
    sec = record.clock(p)[1]
    t, u = (sec(p['bass'][j][1]) for j in (i - 1, i))
    notes = [(sec(n['on']), sec(n['end']), n['m']) for n in p['actions'] if n['hand'] == 'R']
    def grip(at):
        return sorted(m for x, y, m in notes if x <= at + .120 < y)
    before, after = grip(t), grip(u)
    r = dict(before=before, after=after, choice='unsupported')
    if not before or not after:
        return r
    start = min((x for x, y, _ in notes if u - .075 <= x <= u + .120), default=None)
    if start is None:
        return r
    release = max((y for x, y, _ in notes if x < start), default=None)
    if release is None:
        return r
    distance = abs(centre(before) - centre(after))
    gap = max(0, (start - release)*1000)
    choice = ('unsupported' if gap > 250 else 'near' if distance < 5 else
              'breath' if gap >= 45 else 'thin' if len(after) <= 2 else 'full')
    return dict(r, choice=choice, distance=distance, gap_ms=round(gap, 2),
                overlap_ms=round(max(0, release - start)*1000, 2), onset_ms=round((start-u)*1000, 2))


def observation(p, event):
    if __package__:
        from .movement import movement22
    else:
        from movement import movement22
    for i, _, _, actual, reason in movement22.from_player(p):
        if i == event:
            return actual or dict(choice='unsupported', reason=reason)
    return dict(choice='unsupported', reason='outside piece')


def shift_suffix(slots, path, layers, edges, start, direction):
    """Find a legal register for the new clause. Leave every prior structural key alone.

    A second clause may not fit literally an octave higher or lower. Keep the
    pitch classes and minimize the octave displacement error over the suffix,
    only traversing edges that respect the existing counterpoint restrictions.
    """
    import voices
    import math
    prefix = tuple(path[:start])
    rows = {prefix[-1]: (0., prefix)}
    for j in range(start, len(path)):
        a, s = slots[j-1:j+1]
        wanted = path[j]
        next_rows = {}
        edge = edges[j-1]
        for k, v in enumerate(layers[j]):
            if sorted(m % 12 for m in v) != sorted(m % 12 for m in wanted):
                continue
            if j == start and direction * (centre(v) - centre(prefix[-1])) < 5:
                continue
            penalty = sum((m - n - 12 * direction)**2 for m, n in zip(v, wanted)) / 12
            for prev, (cost, history) in rows.items():
                if voices.parallel(a, s, prev, v):
                    continue
                w = float(edge[layers[j-1].index(prev), k])
                if w <= 0 or -math.log(w) >= 30:
                    continue
                item = (cost + penalty - math.log(w), history + (v,))
                if v not in next_rows or item < next_rows[v]:
                    next_rows[v] = item
        rows = next_rows
        if not rows:
            raise ValueError('No admissible register path')
    best = list(min(rows.values())[1])
    audit = voices.audit(slots, best)
    if audit['unprepared'] or audit['parallels'] or any(x[-1] is None for x in audit['required_motion']):
        raise ValueError('Proposed change would interrupt a structural obligation')
    return best


def protected(env, i):
    return set().union(*(m.get(i, ()) for m in (env.enter, env.leave, env.carry)))


def adjust(p, i, events, start, arm):
    """Alter a proposal before the keyboard and fingering solver commit it."""
    s = p.env.sl[i]
    if i not in (start-1, start):
        return events
    row = p.log[-1]
    if any(k in row for k in ('mr04', 'grip04', 'close07', 'motion33', 'basis34')):
        return events
    guard = protected(p.env, i)
    if arm == 'breath' and i == start-1:
        if p.env.leave[i] or p.env.carry[i] or row.get('action') != 'base':
            return events
        cut = p.b - p.kb.ticks(.078)
        if any(h == 'R' and cut - a < p.kb.ticks(.11) for a, b, m, h, k, v in events):
            return events
        return [(a, min(b, cut) if h == 'R' else b, m, h, k, v) for a, b, m, h, k, v in events]
    if i == start and arm == 'thin' and row.get('action') == 'base':
        right = [x for x in events if x[3] == 'R']
        if len(right) != 3 or any(n['u'] > p.a for n in p.held):
            return events
        # Keep the third, the top line, all explicit figures and all exact obligations.
        keep = set(s.must)
        if 3 in s.degrees:
            keep.add(s.degrees[3])
        top = max(e[2] for e in right)
        for x in sorted(right, key=lambda r: (r[2] % 12 != s.b % 12, r[2])):
            if x[2] in guard or x[2] == top:
                continue
            if keep <= {n[2] % 12 for n in right if n != x}:
                return [n for n in events if n != x]
    return events


@contextmanager
def proposal(base, event, direction, arm):
    """Only for the isolated, single-threaded native worker."""
    import play, grips04, voice11
    prepare, choose, perform = voice11.Player.prepare, grips04.choose, play.perform
    start = next(j for j, s in enumerate(base['structure']) if s['event'] == event)
    bass = {}
    for n in base['actions']:
        if n['hand'] == 'L':
            bass.setdefault(n['i'], []).append((round(n['on']*960), round(n['end']*960),
                                                 n['m'], 'L', n['kind'], True))

    def plan(player, i, protect):
        if i != start:
            return prepare(player, i, protect)
        # The earlier keys are now performed. A prior melodic promise or a
        # protected exact resolution vetoes a new register here.
        e = player.env
        if player.due or e.enter[i] or e.carry[i]:
            raise ValueError('Protected continuation')
        path = shift_suffix(e.sl, e.path, *e.graph[:2], start, direction)
        enter, leave, carry, cp = protect(e.sl, path)
        if any(leave[j] != e.leave[j] for j in range(start)):
            raise ValueError('Earlier obligation changed')
        e.path, e.enter, e.leave, e.carry, e.cp = path, enter, leave, carry, cp
        player.response = None

    def place(p, i, events, quiet):
        result = adjust(p, i, choose(p, i, events, quiet), start, arm)
        if i >= start:
            result = [n for n in result if n[3] != 'L'] + bass.get(i, [])
        return result

    def with_clock(**kw):
        return perform(**dict(kw, clock33=[r['mpb'] for r in base['trajectory']]))
    try:
        voice11.Player.prepare, grips04.choose, play.perform = plan, place, with_clock
        yield
    finally:
        voice11.Player.prepare, grips04.choose, play.perform = prepare, choose, perform


def audit(old, p, event, arm, direction):
    """Independent controls on the exported MIDI, after the worker's two validators."""
    import keyaudit, legacy06
    before, clock, ppq = keyaudit.decode(legacy06.encode(old))
    after, now, resolution = keyaudit.decode(legacy06.encode(p))
    if ppq != resolution or now != clock or old['expanded'] != p['expanded']:
        raise ValueError('Clock or score changed')
    if [n for n in before if n[3] != 2] != [n for n in after if n[3] != 2]:
        raise ValueError('Left-hand contacts changed')
    cut = round(p['bass'][event][1] * ppq)
    ms = keyaudit.clock(clock)
    # The optional lift is the only permitted change before the new clause.
    left = {(a,m): min(b,cut) for a,b,m,h in before if a < cut and h == 2}
    right = {(a,m): min(b,cut) for a,b,m,h in after if a < cut and h == 2}
    if left.keys() != right.keys():
        raise ValueError('Earlier attacks changed')
    shifts = []
    for note, end in left.items():
        new = right[note]
        if end != new:
            advance = (ms(cut)-ms(new))/(1000*ppq)
            if new > end or not 0 <= advance <= 160:
                raise ValueError('Changed a prior release outside the join')
            shifts.append([note[1], round(advance,2)])
    row = observation(p, event)
    if row['choice'] == 'unsupported' or direction * row['shift'] < 5:
        raise ValueError('Distant arrival did not sound')
    if arm == 'breath' and not (row['choice'] == 'breath' and row['gap_ms'] <= 170):
        raise ValueError('No short upper-hand gap')
    if arm == 'thin':
        sounding = {m for a,b,m,h in after if h == 2 and a < round((p['bass'][event][1]+p['bass'][event][2])*ppq) and b > cut}
        if len(sounding) != 2 or len(row['after']) != 2:
            raise ValueError('The arriving grip was not two keys')
    if not p['voicelines'] or not all('heard20' in r for r in p['voicelines']):
        raise ValueError('Missing post-execution observations')
    return dict(row, lifts=shifts)


def try_arm(job, respond, base, event, direction, arm):
    with proposal(base, event, direction, arm):
        candidate = respond(job)
    report = audit(base, candidate, event, arm, direction)
    return candidate, report

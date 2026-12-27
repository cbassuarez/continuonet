"""Verified R023 contacts and transition evidence. Offline, including finger witnesses.

The only model dependencies are fingers15, substitution15 and keyaudit. Never use
the completed assignments, release times or solved alternatives as live features.
"""
from collections import defaultdict
from math import isfinite
from operator import index


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _minimum(xs):
    return min((x for x in xs if x is not None), default=None)


def _maximum(xs):
    return max((x for x in xs if x is not None), default=None)


def _clean(v):
    # The player can return NumPy scalars or Python tuples. Export JSON types.
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items()}
    if isinstance(v, (tuple, list)):
        return [_clean(x) for x in v]
    if hasattr(v, 'item'):
        return _clean(v.item())
    if isinstance(v, float):
        _require(isfinite(v), 'Nonfinite physical measurement')
    return v


def _timing(decoded):
    import keyaudit
    raw, tempos, ppq = decoded
    notes = sorted(tuple(map(index, n)) for n in raw)
    tempo = [tuple(map(index, q)) for q in tempos]
    ppq = index(ppq)
    _require(ppq > 0 and tempo and all(v > 0 for _, v in tempo), 'Invalid clock')
    _require(len(notes) == len(set(notes)), 'Duplicate MIDI contact')
    _require(keyaudit.scan(notes, tempo, ppq)['passed'], 'Instrument reset failed')
    return notes, tempo, ppq, keyaudit.clock(tempo)


def _contact_rows(p, notes, tempo, ppq, time):
    import substitution15
    witness = p['fingering']['assignments']
    _require(substitution15.verify(notes, tempo, ppq, witness), 'Invalid finger witness')
    assigned = {(r['tick'], r['end'], r['pitch'], r['track']): r for r in witness}
    rows = []
    for j, n in enumerate(p['actions']):
        a, b, m = round(n['on'] * ppq), round(n['end'] * ppq), index(n['m'])
        h = 0 if n['bass'] else 1 if n['hand'] == 'L' else 2
        finger = assigned.pop((a, b, m, h), None)
        _require(finger is not None and finger['hand'] == n['hand'], 'Action differs from emitted key')
        f = index(finger['finger'])
        parts = [(a, b, f)]
        change = None
        if 'transfer' in finger:
            tr = finger['transfer']
            u, v = index(tr['start']), index(tr['end'])
            first, last = map(index, tr['fingers'])
            _require(a < u < v < b and first == f, 'Invalid silent exchange')
            parts = [(a, v, f), (u, b, last)]
            change = dict(start=u, end=v, fingers=[first,last],
                          overlap_ms=(time(v)-time(u))/(ppq*1000))
        rows.append(dict(action=j, slot=index(n['i']), event=index(n['event']),
                         hand=n['hand'], kind=n['kind'], track=h, pitch=m, tick=a, end=b,
                         finger=f, transfer=change, duration_ms=(time(b)-time(a))/(ppq*1000),
                         segments=[dict(tick=u, end=v, finger=g) for u,v,g in parts]))
    _require(not assigned, 'Unreported emitted contacts')
    return rows


def _segments(rows, time, unit, width):
    """Replay the geometry of fingers15.verify on actual finger intervals."""
    import fingers15
    sequence = sorted((s['tick'], r['action'], part, s)
                      for r in rows for part, s in enumerate(r['segments']))
    last, active, released, keys = {}, [], {}, {}
    for tick, j, part, s in sequence:
        r = rows[j]
        f, hand, pitch = s['finger'], r['hand'], r['pitch']
        now = time(tick)
        # Only the latest released interval per finger and key can be tightest
        # for each cross-finger constraint. Include the end of each transfer.
        for k, u in active:
            if u['end'] <= tick:
                prior = rows[k]
                key = (prior['hand'], u['finger'], prior['pitch'])
                if key not in released or released[key][1]['end'] < u['end']:
                    released[key] = (k, u)
        active = [(k, u) for k, u in active if u['end'] > tick]
        if part == 0:
            old = keys.get(pitch)
            reset = (now - time(old['end'])) / unit if old else None
            r.update(previous_key_action=old['action'] if old else None, reset_ms=reset)
            keys[pitch] = r
        # A lateral straight path over the entire release-to-contact interval
        # supplies a lower bound on average speed, never a measured velocity.
        old = last.get((hand, f))
        s.update(previous_action=None, gap_ms=None, attack_ms=None, travel_keys=None,
                 signed_keys=None, travel_mm=None, minimum_speed_keys_s=None,
                 minimum_speed_mm_s=None, margin_ms=None, flight_required_ms=None)
        if old:
            k, prev = old
            span = fingers15.pos(pitch) - fingers15.pos(rows[k]['pitch'])
            gap, dt = now-time(prev['end']), now-time(prev['tick'])
            clearance = min(gap - (24 + abs(span))*unit, dt - 120*unit)
            _require(clearance >= 0, 'Same finger unavailable')
            distance = abs(span) / 10
            speed = 1000 * distance * unit / gap
            s.update(previous_action=k, gap_ms=gap/unit, attack_ms=dt/unit, travel_keys=distance,
                     signed_keys=span/10, minimum_speed_keys_s=speed,
                     flight_required_ms=24 + abs(span), margin_ms=clearance/unit)
            if width is not None:
                s.update(travel_mm=distance*width, minimum_speed_mm_s=speed*width)
        # Distinct fingers of the same hand. A contacting finger constrains
        # span. A released one can still constrain crossing or a wide leap.
        orient = 1 if hand == 'R' else -1
        tight = []
        for (side, g, other), (k, u) in released.items():
            if hand != side or f == g or k == j:
                continue
            low, high = sorted((f,g))
            span = (pitch-other) * orient * (1 if g < f else -1)
            crossing = {2:5, 3:4, 4:3, 5:1}[high] if low == 1 else 2
            extra = max(0, -crossing-span, span-fingers15.MAX[low][high]-1)
            if not extra:
                continue
            dt = now-time(u['end'])
            _require(dt >= 8*extra*unit, 'Released finger still constrains arrival')
            tight.append(((dt-8*extra*unit)/unit, k, g, dt/unit, 8*extra))
        s['cross'] = None
        if tight:
            margin, k, g, gap, required = min(tight)
            s['cross'] = dict(previous_action=k, finger=g, gap_ms=gap,
                              required_ms=required, margin_ms=margin)
        inter = [v[0] for v in tight if rows[v[1]]['event'] < r['event']]
        if old and rows[old[0]]['event'] < r['event']:
            inter.append(s['margin_ms'])
        s['transition_margin_ms'] = _minimum(inter)
        last[hand, f] = (j, s)
        active.append((j, s))
    # Snapshot after all simultaneous arrivals, independent of action ordering.
    starts = defaultdict(list)
    for tick,j,_,s in sequence:
        starts[tick].append((j,s))
    at = None
    active = []
    for tick, j, part, s in sequence:
        r = rows[j]
        if not active or at != tick:
            at = tick
            active = [(k,u) for k,u in active if u['end'] > tick]
            for k,u in starts[tick]:
                active.append((k,u))
        busy, margins = [], []
        for k, u in active:
            other = rows[k]
            if other['hand'] != r['hand'] or u is s:
                continue
            g = u['finger']
            busy.append(g)
            if k == j:
                continue
            low, high = sorted((s['finger'],g))
            span = abs(r['pitch']-other['pitch'])
            floor = 2 if (low,high) == (2,5) else 1
            margins.append(min(span-floor, fingers15.MAX[low][high]-span))
        s.update(other_occupied=sorted(busy), span_margin_semitones=_minimum(margins))


def _obligations(p, contacts, ppq):
    """Use the player's exact directed resolutions. Separate guide and sounded evidence."""
    slots = p['structure']
    out = []
    def add(i, kind, pitch, destination, rank):
        cut = round(slots[i]['t'] * ppq)
        source = [r for r in contacts if r['track'] == 2 and r['pitch'] == pitch and r['end'] == cut]
        target = [r for r in contacts if r['track'] and r['pitch'] == destination and r['tick'] == cut]
        out.append(dict(slot=i, event=slots[i]['event'], tick=cut, kind=kind,
                        source=pitch, target=destination, rank=rank,
                        release=source[0]['action'] if source else None,
                        arrival=target[0]['action'] if target else None,
                        exact=bool(source and target)))
    for a,b,pc,dest,rank in p.get('counterpoint',{}).get('required_motion',[]):
        if rank is None:
            add(b,'resolution',None,None,None)
            continue
        m, n = slots[a]['voicing'][rank], slots[b]['voicing'][rank]
        _require(m % 12 == pc and n % 12 == dest and m-n in (1,2), 'Invalid resolution guide')
        add(b,'resolution',m,n,rank)
    for c in p.get('cadential',{}).get('cadences',[]):
        for role,rank,m,dest in c['motions']:
            add(c['arrival'],role,m,dest,rank)
    return out


def _posture(rows, i, clocks, slot_end, time, unit):
    """Each hand separately. A positive gap is silence, a negative one is overlap."""
    start, cut = clocks[i-1:i+1]
    before, after = [], []
    earlier, later = time(start)+120*unit, time(cut)+120*unit
    incoming, held, slot, slot_edges = [], [], set(), defaultdict(int)
    for r in rows:
        x, y = r['tick'], r['end']
        if time(x) <= earlier < time(y):
            before.append(r)
        if time(x) <= later < time(y):
            after.append(r)
        if x < cut < y:
            held.append(r)
        if x < slot_end and y > cut:
            slot.add(r['pitch'])
            slot_edges[max(cut,x)] += 1
            slot_edges[min(slot_end,y)] -= 1
        if r['event'] == i:
            incoming.append(r)
    before.sort(key=lambda r:r['pitch'])
    after.sort(key=lambda r:r['pitch'])
    old, new = ([r['pitch'] for r in a] for a in (before, after))
    common = set(old) & set(new)
    held_actions = {r['action'] for r in held}
    continuing = [r['pitch'] for r in before if r['action'] in held_actions and r in after]
    inner = [r['pitch'] for r in before[1:-1] if r['action'] in held_actions]
    change = (new[0]+new[-1]-old[0]-old[-1])/2 if old and new else None
    entry = min((r['tick'] for r in incoming), default=None)
    gap = attack = None
    if entry is not None:
        attack = time(entry)-time(cut)
        end = max((r['end'] for r in rows if r['tick'] < entry), default=None)
        if end is not None:
            gap = time(entry)-time(end)
    breath = bool(not held and gap is not None and 45*unit <= gap <= 250*unit
                  and -75*unit <= attack <= 120*unit)
    def busy(prior):
        return sorted(s['finger'] for r in rows for s in r['segments']
                      if (s['tick'] < cut <= s['end'] if prior else s['tick'] <= cut < s['end']))
    pieces = [s for r in incoming for s in r['segments']]
    count = peak = 0
    later_peak = len(new)
    for t in sorted(slot_edges):
        count += slot_edges[t]
        peak = max(peak, count)
        if time(t) > later:
            later_peak = max(later_peak, count)
    return dict(before=old, after=new, shift=change, first_slot_keys=sorted(slot),
                entry_tick=entry, entry_ms=None if entry is None else attack/unit,
                gap_ms=None if gap is None else gap/unit,
                silence_ms=None if gap is None else max(0,gap)/unit,
                held=sorted(r['pitch'] for r in held), held_actions=sorted(held_actions),
                held_inner=inner, continuing_inner=sorted(set(continuing) & set(inner)),
                reattacked=sorted(common-set(continuing)),
                busy_before=busy(True), busy_after=busy(False),
                transfers_at_cut=[r['action'] for r in held if r['transfer'] and
                                  r['transfer']['start'] < cut < r['transfer']['end']],
                min_margin_ms=_minimum(s['transition_margin_ms'] for s in pieces),
                peak_speed_keys_s=_maximum(s['minimum_speed_keys_s'] for s in pieces
                                            if s['previous_action'] is not None),
                reposition=bool(old and new and old != new), first_slot_peak=peak,
                breath=breath, reduced=len(new) == 2 and slot == set(new),
                late_fill=bool(1 <= len(new) <= 2 < later_peak),
                valid_snapshot=time(cut)>earlier and time(slot_end)>later)


def _bass_travel(rows, i, time, unit):
    """Between consecutive written bass keys, even when the LH changed fingers."""
    import fingers15
    old, new = sorted((r for r in rows if r['track'] == 0 and r['event'] in (i-1,i)),
                      key=lambda r:r['event'])
    f, g = old['segments'][-1]['finger'], new['finger']
    gap = (time(new['tick']) - time(old['end'])) / unit
    dt = (time(new['tick']) - time(old['tick'])) / unit
    span = fingers15.pos(new['pitch']) - fingers15.pos(old['pitch'])
    if f == g:
        minimum = 24 + abs(span)
        margin = min(gap-minimum, dt-120)
    else:
        low, high = sorted((f,g))
        distance = (old['pitch']-new['pitch']) * (1 if f < g else -1)
        crossing = {2:5, 3:4, 4:3, 5:1}[high] if low == 1 else 2
        minimum = 8 * max(0, -crossing-distance, distance-fingers15.MAX[low][high]-1)
        margin = gap-minimum if gap >= 0 else None
    return dict(previous_action=old['action'], action=new['action'], fingers=[f,g],
                signed_keys=span/10, gap_ms=gap, attack_ms=dt, required_ms=minimum,
                margin_ms=margin, overlap=gap < 0)


def analyze(p, decoded, *, clauses=(), white_key_mm=None):
    """Analyze one already validated R023 take. No mutation, sampling or re-solving.

    Contacts are in p['actions'] order. Joins[event-1] describes a bass arrival.
    clauses identifies declared destination bass events, with zero-based indices.
    """
    if white_key_mm is not None:
        white_key_mm = float(white_key_mm)
        _require(isfinite(white_key_mm) and white_key_mm > 0, 'Invalid key width')
    notes, tempo, ppq, time = _timing(decoded)
    unit = 1000 * ppq
    bass = [(round(e[1]*ppq), index(e[0])) for e in p['bass']]
    _require(bass == [(a,m) for a,b,m,h in notes if h == 0], 'Written bass mismatch')
    _require(tempo == [(a, index(t['mpb'])) for (a,m),t in zip(bass,p['trajectory'],strict=True)],
             'Performed clock mismatch')
    marked = set(clauses)
    _require(all(type(i) is int and 1 <= i < len(bass) for i in marked), 'Unknown clause')
    rows = _contact_rows(p,notes,tempo,ppq,time)
    _segments(rows,time,unit,white_key_mm)
    obligations = _obligations(p, rows, ppq)
    score, entries, missing = [], {}, []
    for j,s in enumerate(p['structure']):
        begin, end = round(s['t']*ppq), round((s['t']+s['d'])*ppq)
        i = index(s['event'])
        if not s['part']:
            entries[i] = (begin, end, j)
            _require(bass[i] == (begin,s['b']), 'Slot differs from bass')
        required = sorted(s['must'])
        heard = {r['pitch'] % 12 for r in rows if r['track'] and r['pitch'] > s['b']
                 and r['tick'] < end and r['end'] > begin}
        missing.extend([j, pc] for pc in sorted(set(required) - heard))
        score.append([begin,end,i,s['part'],s['b'],s['text'],required])
    _require(len(entries) == len(bass), 'Missing bass entry')
    hands = {h:[r for r in rows if r['hand']==h] for h in ('L','R')}
    trace = p.get('round024',p.get('round023',{}))
    original = {r['i']:r['choice'] for r in trace.get('movement',())}
    clocks = [a for a,m in bass]
    joins = []
    for i in range(1,len(bass)):
        tick, end, slot = entries[i]
        current = {h:_posture(v,i,clocks,end,time,unit) for h,v in hands.items()}
        current['L']['bass_travel'] = _bass_travel(rows,i,time,unit)
        joins.append(dict(event=i,slot=slot,tick=tick,marked=i in marked,**current,
                          motion=bass[i][1]-bass[i-1][1], choice=original.get(i,'unsupported'),
                          obligations=[r for r in obligations if r['event']==i]))
    summary = dict(contacts=len(rows), transfers=sum(r['transfer'] is not None for r in rows),
                   joins=len(joins), clauses=len(marked), missing=missing,
                   unresolved_exact=sum(not q['exact'] for q in obligations),
                   held_inner=sum(bool(j['R']['held_inner']) for j in joins),
                   moving_inner=sum(bool(j['R']['continuing_inner']) and j['R']['reposition'] for j in joins))
    for h, hand in hands.items():
        parts = [s for r in hand for s in r['segments']]
        summary[h] = dict(contacts=len(hand), segments=len(parts),
                          min_margin_ms=_minimum(s['transition_margin_ms'] for s in parts),
                          peak_speed_keys_s=_maximum(s['minimum_speed_keys_s'] for s in parts),
                          longest_travel_keys=_maximum(s['travel_keys'] for s in parts))
    identity = {k:p.get(k) for k in ('seed','instrument','registration','key','meter','expanded')}
    return _clean(dict(schema='physical24', ppq=ppq, tempo=tempo, identity=identity, score=score,
                       white_key_mm=white_key_mm, contacts=rows, joins=joins, obligations=obligations,
                       summary=summary))


def guard(base, offer, event, *, strict=False):
    """Compare already solved offers. Strict mode also freezes past finger assignments.

    Uncertain thresholds are review signals only. A shorter prior release must
    belong to the optional last upper grip at an expressly marked clause.
    """
    _require(type(event) is int and event >= 1 and event <= min(len(r['joins']) for r in (base,offer)),
             'Unknown arrival')
    old, new = (r['joins'][event-1] for r in (base,offer))
    cut = old['tick']
    errors, risks, lifts, refingered = [], [], [], []
    for k in ('ppq','tempo','identity','score'):
        if base[k] != offer[k]:
            errors.append(k)
    if not (old['marked'] and new['marked']):
        errors.append('unmarked_clause')
    def left(r):
        return sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in r['contacts'] if n['hand']=='L')
    if left(base) != left(offer):
        errors.append('left')
    if offer['summary']['missing']:
        errors.append('silent_figure')
    def obligations(r):
        # Include a future arrival if its preparation is already sounding.
        return {(v['tick'],v['kind'],v['source'],v['target']):v for v in r['obligations']
                if v['tick'] <= cut or (v['release'] is not None and r['contacts'][v['release']]['tick'] < cut)}
    owed, played = obligations(base), obligations(offer)
    if set(owed) != set(played) or any(v['exact'] and not played[k]['exact'] for k,v in owed.items()):
        errors.append('obligation')
    protected = {v['release'] for v in owed.values()}
    def prefix(r):
        return {(n['tick'],n['pitch'],n['track']):n for n in r['contacts'] if n['tick'] < cut}
    prior, now = prefix(base), prefix(offer)
    if set(prior) != set(now):
        errors.append('earlier_attack')
    def fingers(n):
        # A later silent transfer may have been solved retrospectively. Its
        # timing cannot constrain a prefix before either finger has changed.
        return [(s['finger'],s['tick'],s['end'] if s['end'] < min(cut,n['end']) else None)
                for s in n['segments'] if s['tick'] < cut]
    for k,n in prior.items():
        if k not in now:
            continue
        q = now[k]
        if fingers(n) != fingers(q):
            refingered.append(n['action'])
        if n['track'] != 2 or n['end'] == q['end']:
            continue
        if max(n['end'],q['end']) > cut:
            errors.append('held_key')
        elif (n['kind'] not in ('place','spread') or n['slot'] != old['slot'] - 1 or
              n['action'] in protected or q['end'] > n['end']):
            errors.append('earlier_release')
        else:
            lifts.append(n['action'])
    if lifts and not (new['R']['gap_ms'] is not None and new['R']['gap_ms'] > 0 and not new['R']['held']):
        errors.append('no_silence')
    if lifts and not new['R']['breath']:
        risks.append('gap_outside_breath_window')
    if refingered:
        (errors if strict else risks).append('earlier_finger')
    if offer['summary']['unresolved_exact']:
        risks.append('inspect_resolution_timing')
    if new['R']['late_fill']:
        risks.append('late_fill')
    if not new['R']['valid_snapshot']:
        risks.append('short_snapshot')
    for h in ('L','R'):
        m = new[h]['min_margin_ms']
        if m is not None and m < 10:
            risks.append(h + '_margin_under_10ms')
    return dict(passed=not errors, errors=sorted(set(errors)), risks=risks, lifts=lifts,
                refingered=refingered, same_fingers=not refingered and set(prior)==set(now),
                strict=bool(strict), event=event, before=old['R']['before'], after=new['R']['after'],
                reduced=(new['R']['reduced'] and len(old['R']['first_slot_keys'])>2),
                gap_ms=new['R']['gap_ms'], breath=new['R']['breath'])

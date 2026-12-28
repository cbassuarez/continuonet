# Appended to the existing worker bridge by form_patch.install. Only a verified
# realization can supply a hand, heard ornaments or a pause to another strain.
import json
import cadence9
import decisions
import organ_return
from r024.ledger24 import fingerprint
from r029.join29 import require, state_of
from r106 import form106


def _strains(c, plan):
    order, counts = plan['order'], plan['counts']
    require(''.join(order) == {'binary': 'AABB', 'rondeau': 'ABACA'}.get(plan['kind'])
            and len(order) == len(counts) and all(type(n) is int and n >= 3 for n in counts),
            'Invalid repeat order')
    words = c['text'].replace('|', ' ').split()
    require(sum(counts) == len(words), 'Incomplete repeat plan')
    strains, start = {}, 0
    for name, n in zip(order, counts):
        stop = start + n
        text = words[start:stop]
        require(text == strains.setdefault(name, text), 'Written return changed')
        yield name, start, stop
        start = stop


def _part(c, words, slots, start, stop, lead):
    # The UI indexes silence and tasto solo by bass notes, but lightness by
    # changes of figure. A lead is the next strain's first two actual events.
    where = list(range(start, stop))
    if lead:
        where.extend(i % len(words) for i in (stop, stop + 1))
    part = dict(c, passes=1, text=' '.join(words[start:stop]))
    if lead:
        part['finish'] = ' '.join(words[i] for i in where[-2:])
    part['silent'] = [j for j, i in enumerate(where) if i in c.get('silent', ())]
    part['hands'] = [[j, *mode] for j, i in enumerate(where)
                     for k, *mode in c.get('hands', ()) if i == k]
    changes = (k for i in where for k in range(slots[i], slots[i + 1]))
    part['light'] = [j for j, k in enumerate(changes) if k in c.get('light', ())]
    return part


def _terminal_identity(c, words):
    # An Italian close may supply a major third only at the last tonic. R106
    # identifies the *effective* harmony. Use its own written-score planner
    # to address the same literal strain under this final inflection.
    m = c['meter']
    sig = [int(x) for x in m.split('/')] if isinstance(m, str) else [m, 4]
    bar = sig[0] * 4 / sig[1]
    src, slots, events, _, _ = decisions.written(' '.join(words), c['key'], bar, None, 1, None)
    cadence9.plan(slots, events, src, bar, c.get('closing', 'key'))
    score = dict(time_signature=sig, bass=src['events'], structure=[vars(s) for s in slots])
    return form106.identity(score, 0, len(words), form106.words(score))


def _remember(after, archive, label, next_label, score, terminal=None):
    # Keep the immediate predecessor for hand, voice and pulse. Only R106's
    # *statement* history is addressed by strain. Save it before changing focus.
    body = state_of(after)
    archive[label] = body['form106']
    outgoing = dict(body)
    outgoing.pop('form106')
    if next_label in archive:
        previous = archive[next_label]
        outgoing['form106'] = dict(previous, score=terminal) if terminal else previous
    outgoing['strains'] = {'score': score, 'heard': dict(archive)}
    return dict(body=outgoing, digest=fingerprint(outgoing))


def _form(c):
    plan = c.pop('form')
    passes = c['passes']
    require(type(passes) is int and 1 <= passes <= 8, 'Invalid pass count')
    path = list(_strains(c, plan)) * passes
    words = c['text'].replace('|', ' ').split()
    slots = [0]
    for token in words:
        slots.append(slots[-1] + 1 + token.count('-'))
    previous = c.pop('continuation', {}) or {}
    after = previous.get('after')
    before = after and after['digest']
    keep = previous.get('keep')
    lead = c.pop('finish', '').split()
    require((keep is None and not lead) or (keep == len(words) * passes and lead == words[:2]),
            'Invalid outer repeat boundary')
    score = fingerprint([plan, c['text'], c['key'], c['meter']])
    archive = {}
    if after:
        stored = state_of(after).get('strains', {})
        require(stored.get('score') == score, 'Continuation belongs to another form')
        archive = dict(stored['heard'])
        require(set(archive) == set(plan['order']) and after['body']['form106'] == archive[path[0][0]],
                'Incomplete return history')
        for log in archive.values():
            form106.validate({'form106': log})

    bass, notes, trace = [], [], []
    elapsed = 0
    for j, (name, start, stop) in enumerate(path):
        more = j + 1 < len(path) or keep is not None
        part = _part(c, words, slots, start, stop, more)
        part['seed'] = (c['seed'] - 1 + 7919 * j) % 999999 + 1
        cut = stop - start if more else None
        part['continuation'] = dict(after=after, keep=cut)
        protected = bool(part.get('hands') or part.get('silent'))
        r = json.loads(_read(part, section=True))
        if 'error' in r:
            if isinstance(r.get('note'), int):
                r['note'] += start
            r['error'] = 'Strain ' + name + ': ' + r['error']
            return r
        join = r['join29']
        require(join['before'] == (after and after['digest']) and join['keep'] == cut and
                join['after']['body']['closed'] == (not more), 'Incorrect hand at repeat')
        after = join['after']
        if more:
            following, a, b = path[(j + 1) % len(path)]
            final = j + 2 == len(path) and keep is None
            terminal = _terminal_identity(c, words[a:b]) if final else None
            after = _remember(after, archive, name, following, score, terminal)
        # Exactly the same cut and 10 ms attack margin as R029 and Performance.add.
        # The outer transport owns any gap *before* this complete request.
        if j:
            elapsed += join['pause_ms'] / 1000
        limit = r['bass'][cut] if more else r['length']
        observed, = r['variation']
        require(observed['first'] == 0 and observed['stop'] == stop - start,
                'Preview entered strain history')
        trace.append(dict(label=name, first=len(bass), stop=len(bass) + stop - start,
                          seed=r['seed'], previous=observed['previous'], played=observed['played'],
                          pause_ms=join['pause_ms'], midiSHA256=r['sha256']))
        issued = len(notes)
        bass.extend(elapsed + t for t in r['bass'][:cut])
        notes.extend([m, elapsed + on, elapsed + min(off, limit), u]
                     for m, on, off, u in r['notes'] if not more or on < limit - .01)
        require(len(notes) - issued == join['notes'], 'Schedule differs from the verified hand')
        if c['instrument'] == 'organ':
            trace[-1]['organ'] = organ_return.register(
                notes[issued:], join, part['continuation']['after'], elapsed, protected=protected)
        elapsed += limit

    if keep is not None:
        bass.append(elapsed)  # outer Performance.add consults this cut, then discards it
    return dict(seed=c['seed'], notes=notes, bass=bass, length=elapsed,
                sha256=fingerprint([notes, bass, elapsed]),
                trace=dict(kind=plan['kind'], sections=trace),
                join29=dict(before=before,
                            after=after, pause_ms=trace[0]['pause_ms'], keep=keep))


def realize(config):
    c = json.loads(config)
    if 'form' not in c:
        return _read(c)
    try:
        return json.dumps(_form(c))
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        return json.dumps(dict(error='Form: ' + str(exc)[:300]))

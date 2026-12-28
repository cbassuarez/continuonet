"""Add whole cycles to one heard, fully selected shake. Keep both edges."""
from collections import Counter
import json
from statistics import mean
import gesture176 as g


def timings(n, travel, lean, finish):
    """One onset-to-onset span, with a small acceleration into the resolution."""
    if n == 2:
        return [1 + lean, 1 - lean]
    width = min(finish, n - 3)
    surge = .090 if travel else .15
    weights = []
    for i in range(n):
        if i == 0:
            w = 1 + lean
        elif i < n - width:
            w = 1 + .036 * (i == 1) + (.012 if i % 2 else -.012)
        else:
            w = 1 - surge * ((i - (n - width) + 1) / width) ** .85
        weights.append(w)
    return weights


def shapes(rows):
    keys = [x[2] for x in rows]
    if not g.alternating(keys) or len(keys) not in (3, 9):
        return
    if len({x[3:9] for x in rows}) != 1 or rows[0][3:5] != ('practice','R'):
        return
    start, stop = rows[0][0], rows[-1][0]
    scale = rows[0][8] / g.UNIT
    span = (stop - start) * scale
    lifted = [b[0] - a[1] for a,b in zip(rows,rows[1:])]
    if min(lifted) < 0:
        return
    travel = min(lifted) * scale >= .027
    prior = len(rows) - 1
    for n in range(prior + 2 * min(3,prior // 2), prior - 1, -2):
        if span / n < (.124 if travel else .079):
            continue
        widths = (4, 2) if n >= 10 else (2, 4)
        seen = set()
        for width in widths:
            for lean in (.14, .09, .18, .055):
                weights = timings(n, travel, lean, width)
                # Fit the whole envelope to the available duration. Keep enough
                # time to reset the same key, including after tick rounding.
                avg = span / n
                normal = [v / mean(weights) for v in weights]
                minimum = .121 if travel else .075
                if min(normal) * avg < minimum:
                    blend = (1 - minimum / avg) / (1 - min(normal))
                    normal = [1 + blend * (v - 1) for v in normal]
                on = [start + round((stop-start) * sum(normal[:i]) / n) for i in range(n+1)]
                if tuple(on) in seen:
                    continue
                seen.add(tuple(on))
                gaps = [(b-a) * scale for a,b in zip(on,on[1:])]
                if min(gaps) < (.120 if travel else .061):
                    continue
                if min(a+b for a,b in zip(gaps,gaps[1:])) < .148:
                    continue
                if gaps[-1] >= gaps[-2] or (n > 2 and
                   (gaps[-2] >= gaps[-3] or mean(gaps[-2:]) >= mean(gaps[-4:-2])*.965)):
                    continue
                new = []
                for i,(a,b) in enumerate(zip(on,on[1:])):
                    wait = lifted[i % prior]
                    if not travel:
                        wait = max(round(.009/scale), round(wait * prior / n))
                    new.append((a,b-wait,*rows[i%2][2:]))
                if any((b-a)*scale < .036 for a,b,*_ in new):
                    continue
                yield new + [rows[-1]]


def line(base, rule, edits):
    ids = rule['ids']
    rows = g.vector(base, ids)
    seq, = [s for name,s in g.family(rows) if name == 'practice'
            and g.alternating([rows[i][2] for i in s])]
    selected = [ids[i] for i in seq]
    original = [rows[i] for i in seq]
    played = [edits[k][1] if k in edits else row for k,row in zip(selected,original)]
    if original[0][0] != played[0][0] or original[-1][1] != played[-1][1]:
        raise ValueError('Mismatched ornament boundaries')
    shape = played if len(original)==3 else original
    choices = list(shapes(shape))
    rank = rule['sustain178']
    if rank >= len(choices):
        raise ValueError('No admissible contour')
    return selected, original, choices[rank]


def issue(p, i, events, original, trial):
    if i != original[0][5]:
        return events
    row = p.log[-1]
    prefix = row.get('fork') or {}
    if (prefix.get('chosen') != 'space' or prefix.get('prefix') != len(original)
        or list(row.get('onsets',())) != [n[0] for n in original]
        or list(row.get('keys',())) != [n[2] for n in original]):
        return events
    hits = sorted((e for e in events if e[3:5] == ('R','practice')), key=lambda e:e[0])
    if [(a,m) for a,b,m,*_ in hits] != [(x[0],x[2]) for x in original]:
        return events
    # Feed the extended prefix through the ordinary keybed and voice memory.
    # Leave the last lift to the original hold and carry mechanism.
    played = [(a,b,m,*hits[k%2][3:]) for k,(a,b,m,*_) in enumerate(trial[:-1])]
    played.append((trial[-1][0], *hits[-1][1:]))
    result = [e for e in events if e[3:5] != ('R','practice')] + played
    result.sort(key=lambda x:x[0])
    on = [r[0] for r in played]
    row['onsets'] = on
    row['keys'] = [r[2] for r in played]
    row['steps'] = [row['steps'][j%2] for j in range(len(played))]
    row['fork'] = dict(prefix, prefix=len(on), ending_seconds=p.kb.sec(p.b-on[-1]))
    row['timing'] = dict(row['timing'], prefix_gaps=[p.kb.sec(b-a) for a,b in zip(on,on[1:])])
    row['sustain178'] = (len(original),len(played))
    return result


def identity(obj):
    return json.dumps(obj,sort_keys=True,default=lambda x:x.item())


def check(old, new, ids, original, trial, other):
    import reader, acoustics11, keyaudit, substitution15
    for k in ('seed','key','instrument','meter','length','time_signature','structure','bass',
              'expanded','registration','counterpoint'):
        if old[k] != new[k]:
            return k
    def path(p):
        return [(t['mpb'],t['action'],t['mode']) for t in p['trajectory']]
    if path(old) != path(new):
        return 'path'
    if len(new['actions']) != len(old['actions']) + len(trial) - len(ids):
        return 'count'
    if not new['voicelines'][original[0][5]].get('sustain178'):
        return 'withdrawn'
    ranks = list(acoustics11.registered(old))
    wanted = Counter()
    for j,action in enumerate(old['actions']):
        if j in ids:
            continue
        if j in other:
            t,u,m = other[j][1][:3]
            action = dict(action,on=t/960,end=u/960,m=m)
        wanted[identity(action),int(ranks[j])] += 1
    for index,(a,b,m,*_) in enumerate(trial):
        j = ids[-1] if index==len(trial)-1 else ids[index%2]
        target = dict(old['actions'][j],on=a/960,end=b/960,m=m)
        wanted[identity(target),int(ranks[j])] += 1
    actual = Counter((identity(a),int(r)) for a,r in
                     zip(new['actions'],acoustics11.registered(new),strict=True))
    if wanted != actual:
        return 'action'
    def hands(left,right,offset=0):
        def outside(assignments,rows,project):
            skip = {(offset+x[0],x[2],2) for x in rows}
            shifts = {(offset+x[0],x[2],2):(x,y) for x,y in other.values()} if project else {}
            pending = Counter()
            for action in assignments:
                k = (action['tick'],action['pitch'],action['track'])
                if k in skip:
                    continue
                if k in shifts:
                    x,y = shifts[k]
                    action = dict(action,tick=offset+y[0],end=action['end'] if x[1]==y[1] else offset+y[1])
                pending[identity(action)] += 1
            return pending
        return outside(left,original,True) == outside(right,trial,False)
    if not hands(old['fingering']['assignments'],new['fingering']['assignments']):
        return 'fingers'
    x,y = [p['round024'].get('join29') or {} for p in (old,new)]
    if bool(x)!=bool(y) or any(x.get(k)!=y.get(k) for k in ('before','keep','pause_ms','resolved','edits')):
        return 'entry'
    if x:
        a,b = [j['after']['body'] for j in (x,y)]
        if any(a[k]!=b[k] for k in ('starts','last','owed','stages','closed','instrument')):
            return 'promise'
        if any(a['physical'][k]!=b['physical'][k] for k in ('tempo','cut')):
            return 'clock'
        if not hands(a['physical']['rows'],b['physical']['rows'],a['starts'][-1]):
            return 'joined fingers'
    decoded = keyaudit.decode(reader.verified24(new))
    if not keyaudit.scan(*decoded)['passed'] or not substitution15.verify(*decoded,new['fingering']['assignments']):
        return 'keyboard'


def rehearse(read, args, kw, base, slots, rules, support):
    import reader, voice15
    from r122 import speak122
    from r174.pickup import drafts
    changed = {}
    focus, = [r for r in rules if 'sustain178' in r]
    for rule in rules:
        score,kind,edits = list(support.options(base,rule))[rule['admitted']]
        if score<=0 or rule['axis']!=kind or any(x[2]!=y[2] for x,y in edits.values()):
            return None
        if rule is focus:
            try:
                ids, original, trial = line(base,rule,edits)
            except ValueError:
                return None
        else:
            changed.update(edits)
    prior = speak122.before.current()
    def before(p,i,events):
        usual = prior(p,i,events)
        edited = support.project(p,i,usual,changed)
        return issue(p,i,edited,original,trial)
    with reader._LOCK,drafts.drafts(slots,False),speak122.before.using(before):
        try:
            new=read(*args,**kw)
            reason=check(base,new,ids,original,trial,changed)
            if reason is None:
                support.log('accepted178',ids,len(trial),len(changed))
                return new
            support.log('blocked178',reason)
        except (AssertionError,ValueError,voice15.Blocked,IndexError,KeyError) as exc:
            support.log('denied178',type(exc).__name__,str(exc)[:70])
    return None

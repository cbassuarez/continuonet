"""Distribute scalar mass between continuous motion and turning motion."""
import math
from inflect13 import run


def straight(keys):
    if len(keys) < 4:
        return False
    sign = 1 if keys[1] > keys[0] else -1
    return all(0 < sign * (b-a) <= 2 for a,b in zip(keys, keys[1:]))


def balance(player, slot, base, candidates, features):
    """Keep the exact total option mass and relative scores within each class.

    Work on eligible native offers, before the native draw and keyboard solve.
    Reuse the player's learned offsets so the group odds refer to the actual
    draw distribution. Preserve masks, free ornaments and non-scalar lines.
    """
    if not getattr(player, 'scalar', False) or slot in player.block_scale:
        return base
    forward, turning = [], []
    for j,c in enumerate(candidates):
        if base[j] <= -1.e5 or run(tuple(c['source']['steps'])) < 4:
            continue
        if straight(c['keys']):
            forward.append(j)
        else:
            turning.append(j)
    if not forward or not turning:
        return base
    import numpy as np
    logits = np.asarray(base) + np.asarray(features) @ player.w12
    logits = logits + np.asarray(player.X13[11]) @ player.theta13
    first, second = (float(np.logaddexp.reduce(logits[group])) for group in (forward, turning))
    # Allow two parts through-motion to one part reversal when both are legal,
    # without suppressing a stronger existing preference for through-motion.
    if first - second >= math.log(2):
        return base
    total = float(np.logaddexp(first, second))
    adjusted = np.array(base, dtype=float, copy=True)
    adjusted[forward] += total + math.log(2/3) - first
    adjusted[turning] += total + math.log(1/3) - second
    return adjusted


def costs(lo, hi, ascending):
    """Order a released RH step. Cross to a white-key thumb when useful."""
    from fingers15 import BLACK
    def cost(f, g):
        # f and g are on the lower and higher key, in either time order.
        if not ascending:
            f,g = g,f
        if g == f + 1:
            return 0
        if g > f:
            return 48*(g-f-1)
        if g == 1 and f in (2,3,4) and hi % 12 not in BLACK:
            return 2 if f in (3,4) else 4
        return 1024
    return tuple(tuple(cost(i,j) for j in range(6)) for i in range(6))


def finger(kb, check):
    """Solve the whole hand on the actual notes, before committing a witness.

    Add soft links only for the played one-way scales. Each hard edge remains.
    A missing contact or a solution needing finger transfers retains its native
    witness. No pitches, onset times, durations or hand ownership are changed.
    """
    lines = [r for r in kb.right.log if r.get('type')=='diminution'
             and straight(r.get('keys',()))]
    if not lines or any('transfer' in c for c in check['assignments']):
        return check
    import fingers15, keyaudit, substitution15, voice15
    all_notes = sorted(voice15.parts(kb.notes))
    notes = [n for n in all_notes if n[3] == 2]
    links = {}
    for line in lines:
        anchors = []
        for p,t in zip(line['keys'],line['onsets']):
            j = next((i for i,(a,b,q,h) in enumerate(notes) if p==q and a<=t<b), None)
            if j is None:
                break
            anchors.append(j)
        if len(anchors)!=len(line['keys']):
            continue
        for i,j in zip(anchors,anchors[1:]):
            if i < j:
                p,q = notes[i][2], notes[j][2]
                links[i,j] = costs(min(p,q),max(p,q),p<q)
    if not links:
        return check
    tempo = kb.right.tempo15
    right, err = fingers15._hand('R',notes,keyaudit.clock(tempo),960000,links)
    if err:
        return check
    rows = sorted(right + [c for c in check['assignments'] if c['hand']=='L'],
                  key=lambda c:(c['tick'],c['end'],c['pitch'],c['track']))
    if substitution15.verify(all_notes,tempo,960,rows):
        return dict(check,assignments=rows)
    return check


def free_fingers(player,i,window,promised,fixed):
    """If scalar motion is cramped, try a lift of a free support chord tone.

    Trial includes all contacts in the native window. Only allow an earlier
    release where the *whole* scalar segment becomes conventionally fingerable.
    Keep all fixed notes, entries, prior contacts and required harmonic coverage.
    """
    row,kb = player.log[-1],player.kb
    if row.get('type')!='diminution' or not straight(row.get('keys',())):
        return
    import fingers15, keyaudit
    a,b = player.a,player.b
    keys,times = row['keys'],row['onsets']
    hand = [n for n in window if n['hand']=='R']
    protected = set(keys) | set(fixed) | set(player.env.enter[i])
    support = [n for n in hand if n['m'] not in protected and n['a']>=a and n['u']<=b
               and n.get('kind') in ('place','spread')
               and row.get('handoff',{}).get('release')!=n['u']]
    if not support:
        return
    time = keyaudit.clock(player.tempo15)

    def fits(lift=(),cut=0):
        notes = sorted((n['a'],cut if any(n is x for x in lift) else n['u'],n['m'],2) for n in hand)
        path = []
        for p,t in zip(keys,times):
            if t>=b:
                break
            idx = next((j for j,(x,u,q,h) in enumerate(notes) if q==p and x<=t<u),None)
            if idx is None:
                return False
            path.append(idx)
        links = {}
        for x,y in zip(path,path[1:]):
            if x>=y:
                return False
            p,q = notes[x][2],notes[y][2]
            links[x,y] = costs(min(p,q),max(p,q),p<q)
        rows,err = fingers15._hand('R',notes,time,960000,links)
        return not err and bool(links) and all(
            cost[rows[x]['finger']][rows[y]['finger']]<6 for (x,y),cost in links.items())

    if fits():
        return
    for tick in reversed(times[1:]):
        if tick>=b:
            continue
        cut = tick-kb.ticks(.065)
        for n in support:
            x,m,u = n['a'],n['m'],n['u']
            if not max(a+round(.32*(b-a)),x+kb.ticks(.14),promised.get((x,m),0))<=cut<u:
                continue
            if fits((n,),cut):
                row.setdefault('earlier15',[]).append([m,x,u,cut])
                n.update(u=cut,off=kb.abs(cut))
                return

    # If two grip tones jointly pin the moving hand, free them only after
    # most of the harmony has sounded, and only on a successful full trial.
    if len(support)==2:
        for tick in reversed(times[1:]):
            if tick>=b:
                continue
            cut=tick-kb.ticks(.065)
            if cut<a+round(.55*(b-a)):
                continue
            if not all(max(n['a']+kb.ticks(.14),promised.get((n['a'],n['m']),0))<=cut<n['u'] for n in support):
                continue
            if fits(support,cut):
                for n in support:
                    row.setdefault('earlier15',[]).append([n['m'],n['a'],n['u'],cut])
                    n.update(u=cut,off=kb.abs(cut))
                return

"""Observe completed R023 contacts. A guide rank is a model attribution, not a score part."""
from bisect import bisect_right
from collections import Counter, defaultdict

PPQ = 960
NAMES = ('v0', 'v1', 'v2')
RANK_TAG = {'diminution-'+letter:rank for rank,letter in enumerate('TAS')}
ORNAMENT = frozenset(('practice','strand','trill','turn','upper','lower','print',
                       'period','tremolo','ornament','head','motion33','motion34','grip04',
                       'return22','collect','shake','imitation','tirata','close07','grace04'))
PRIORITY = ('bass','preparation','resolution','suspension','ornament','doubling',
            'carry','support','unknown')


def _tick(q):
    return round(q*PPQ)


def _obligations(slots):
    """Underlying degrees, independent of whether a proposed resolution was played."""
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        before,after = ({int(k):v for k,v in s['degrees'].items()} for s in (a,b))
        move = (b['b']-a['b'])%12
        if move==0:
            pairs = [(d,e) for d,e in ((4,3),(7,6),(9,8),(6,5)) if d not in after]
        elif move==5 and a['role']=='7':
            pairs = [(7,3)]
        else:
            continue
        for d,e in pairs:
            if d in before and e in after and (before[d]-after[e])%12 in (1,2):
                yield i,d,e,before[d],after[e]


def audit(p):
    """Return one row per depression, plus concerns that cannot belong to a single key.

    The guide, logged hearing and intended ornament provide separate candidate sets.
    Overlapping roles and conflicting ranks are deliberately retained. Links are outgoing.
    """
    slots = p['structure']
    keys = p['actions']
    starts = [_tick(s['t']) for s in slots]
    stops = [_tick(s['t']+s['d']) for s in slots]
    if not starts or any(a>=b for a,b in zip(starts,stops)) or starts[1:]!=stops[:-1]:
        raise ValueError('Expected contiguous written slots at 960 PPQ')
    windows = [(_tick(k['on']),_tick(k['end'])) for k in keys]
    grips = [tuple(s['voicing']) for s in slots]
    # A finger can support different voices during one phrase.
    assigned = {(f['tick'],f['end'],f['pitch'],f['hand'])
                for f in p.get('fingering',{}).get('assignments',())}
    names = [set() for _ in keys]
    tracks = [defaultdict(set) for _ in keys]
    proof = [set() for _ in keys]
    roles = [set() for _ in keys]
    links = [[] for _ in keys]
    holds = [[] for _ in keys]
    seen = defaultdict(list)
    by_key = defaultdict(list)
    by_start = defaultdict(list)
    warnings = Counter()
    unresolved = []
    ornaments = set()
    def assign(index,slot,name,source):
        names[index].add(name)
        tracks[index][slot].add(name)
        proof[index].add(source)

    for index,(n,(a,b)) in enumerate(zip(keys,windows)):
        i=bisect_right(starts,a)-1
        if not (0<=i<len(slots) and a<b<=stops[-1]):
            raise ValueError('Invalid key interval')
        m=n['m']
        kind=n['kind']
        if (a,b,m,n['hand']) in assigned:
            proof[index].add('finger')
        if i!=n['i']:
            warnings['origin-slot']+=1
        if n['bass']:
            if n['hand']=='L' and slots[i]['b']==m and a==starts[i] and not slots[i].get('part'):
                assign(index,i,'bass','written-bass')
                roles[index].add('bass')
            else:
                warnings['bass-mismatch']+=1
        elif n['hand']=='L':
            if kind in ('octave','cadence-octave') and abs(m-slots[i]['b'])==12:
                roles[index].add('doubling')
                proof[index].add('bass-octave')
            elif kind in ORNAMENT:
                roles[index].add('ornament')
            else:
                roles[index].add('support')
        elif n['hand']=='R':
            if kind in RANK_TAG:
                assign(index,i,NAMES[RANK_TAG[kind]],'rank-tag')
            if kind in ORNAMENT or kind in RANK_TAG:
                ornaments.add(index)
            by_start[i,m,a].append(index)
        # "through" counts whole bass events. A hold across parts of a 4-3 has
        # no new bass event, so intersect the actual interval with every cut.
        j=i
        while j<len(slots) and starts[j]<b:
            if j>i:
                holds[index].append(j)
                roles[index].add('carry')
            if n['hand']=='R' and not n['bass']:
                lo,hi=max(a,starts[j]),min(b,stops[j])
                seen[j,m,lo,hi].append(index)
                by_key[j,m].append(index)
                for rank,pitch in enumerate(grips[j]):
                    if pitch==m:
                        assign(index,j,NAMES[rank],'guide')
                        roles[index].add('support')
            j+=1

    for line in p.get('voicelines',()):
        i=line['slot']
        if not (0<=i<len(slots)) or tuple(line.get('grip',grips[i]))!=grips[i]:
            warnings['stale-grip']+=1
            continue
        for rank,part in enumerate(line.get('voices',())):
            for pitch,a,b in part:
                match=seen.get((i,pitch,a,b),())
                if len(match)!=1 or rank>=len(NAMES):
                    warnings['unmatched-hearing']+=1
                    continue
                index=match[0]
                assign(index,i,NAMES[rank],'heard')
        def gesture(m,t,rank,origin,ornament):
            # An explicitly bound endpoint is supplied by the next slot. A carried
            # principal can already be down when the first turn starts.
            bound = line.get('action')=='bind' and t==stops[i]
            slot = i+int(bound)
            match=by_start.get((slot,m,t),())
            if bound:
                origin,ornament='bound',False
            elif not match and t==starts[i]:
                match=[j for j in by_key.get((i,m),()) if windows[j][0]<t<windows[j][1]]
                origin='held-principal'
            if len(match)!=1 or rank not in range(len(NAMES)):
                warnings['unmatched-gesture']+=1
                return
            index=match[0]
            assign(index,slot,NAMES[rank],origin)
            if ornament:
                ornaments.add(index)
        if 'rank' in line:
            for m,t in zip(line.get('keys',()),line.get('onsets',())):
                gesture(m,t,line['rank'],'gesture',True)
        if 'mr04' in line:
            sign=line['mr04']
            for t,u,m in sign['contacts']:
                gesture(m,t,sign['rank'],'sign',sign['family']!='plain')
        if line.get('handoff'):
            h=line['handoff']
            for index in by_start.get((i,h['key'],h['landing']),()):
                proof[index].add('handoff')

    for index in ornaments:
        roles[index].add('ornament')
    # A structural anchor is a real depression of the guide key, never a pitch
    # class or interpolated missing attack. Keep the last departure and first arrival.
    for contacts in by_key.values():
        contacts.sort(key=lambda j:windows[j])
    obligations = defaultdict(set)
    for left,right,pc,goal,r in p.get('counterpoint',{}).get('required_motion',()):
        obligations[left,right,pc,goal].add(r)
    def connect(a,b,i,rank,kind):
        links[a].append(dict(kind=kind,to=b,slot=i,next_slot=i+1,voice=NAMES[rank],
                             delta=keys[b]['m']-keys[a]['m']))
    resolved=set()
    for i,d,e,pc,goal in _obligations(slots):
        expected=obligations.get((i,i+1,pc,goal))
        matches=[]
        for rank,(m,n) in enumerate(zip(grips[i],grips[i+1])):
            if (expected and rank not in expected) or m%12!=pc or n%12!=goal or m-n not in (1,2):
                continue
            for a in by_key.get((i,m),()):
                for b in by_start.get((i+1,n,starts[i+1]),()):
                    if windows[a][1]==starts[i+1]:
                        matches.append((a,b,rank))
        if len(matches)!=1:
            unresolved.append(dict(slot=i,degrees=[d,e],candidates=len(matches)))
            continue
        a,b,rank=matches[0]
        connect(a,b,i,rank,'resolution')
        resolved.add((i,rank))
        roles[b].add('resolution')
        proof[b].add('step-target')
        proof[a].add('step-source')
        if i in holds[a] and (d,e) in ((4,3),(7,6),(9,8)):
            roles[a].update(('preparation','suspension'))
            proof[a].add('held-dissonance')
    for i,(before,after) in enumerate(zip(grips,grips[1:])):
        for rank,(m,n) in enumerate(zip(before,after)):
            if (i,rank) in resolved:
                continue
            start,finish=by_key.get((i,m)),by_key.get((i+1,n))
            if not start or not finish:
                continue
            a,b=start[-1],finish[0]
            if a==b:
                proof[a].add('held-guide')
                continue
            if windows[b][0]<starts[i+1]:
                # A guide moved onto an already depressed key in another rank.
                # The rank change is visible in its path. No new attack occurred.
                proof[b].add('rank-change')
                continue
            if tracks[a][i]==tracks[b][i+1]=={NAMES[rank]}:
                connect(a,b,i,rank,'reattack' if m==n else 'guide')

    rows=[]
    for index,candidates in enumerate(names):
        status='assigned' if len(candidates)==1 else 'ambiguous' if candidates else 'unknown'
        functions=[role for role in PRIORITY if role in roles[index]] or ['unknown']
        path=[[i,sorted(v)] for i,v in sorted(tracks[index].items())] if len(candidates)>1 else []
        rows.append(dict(voice=next(iter(candidates)) if status=='assigned' else None,
                         voices=sorted(candidates),role=functions[0],roles=functions,
                         status=status,evidence=sorted(proof[index]),holds=holds[index],
                         path=path,links=links[index]))
    return dict(rows=rows,counts=dict(Counter(r['status'] for r in rows)),unresolved=unresolved,
                warnings=dict(warnings))


def annotate(p):
    """Return the ledger columns in the exact order of p['actions']."""
    return audit(p)['rows']

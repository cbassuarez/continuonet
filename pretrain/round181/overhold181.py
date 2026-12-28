"""Hold a consonant grip through a sweep, shade an ordinary line more lightly."""
from collections import defaultdict
from contextvars import ContextVar
from functools import lru_cache
import json
from math import ceil
from pathlib import Path

pending = ContextVar('hold181', default=None)


@lru_cache(1)
def preserved():
    return frozenset(json.loads(Path(__file__).with_name('preserve181.json').read_bytes()))


def reach(note, future, ceiling, ticks):
    """Honor the current hand, including travel after a release."""
    from fingers15 import _overlap, pos
    f, m = note['finger'], note['pitch']
    for other in future:
        at, pitch = other['tick'], other['pitch']
        if at > ceiling + ticks(200):
            break
        if pitch == m:
            ceiling = min(ceiling, at-ticks(56))
        if 'transfer' in other:
            ceiling = min(ceiling, at-ticks(64))
        elif other['hand']=='R':
            g = other['finger']
            if f == g:
                ceiling = min(ceiling, at-ticks(28+abs(pos(pitch)-pos(m))))
            elif _overlap(pitch-m)[f][g] < 0:
                ceiling = min(ceiling, at-ticks(32))
        elif pitch >= m:
            ceiling = min(ceiling, at)
    return ceiling


def locked(flow):
    """Existing strokes with a specific release contract take priority."""
    if not flow:
        return set()
    skip={e[0] for d in flow.get('ring66',()) for e in d.get('edits',())}
    times=flow['times']
    for j,*_ in flow.get('ring160',()):
        skip.add(times[j-2])
    brush=flow.get('brush69')
    if brush:
        j=brush['index']
        skip.update(times[max(0,j-2):j+11])
    return skip


def offers(p, uniform=False):
    """Use only the unissued rehearsal. Never edit a committed note."""
    import gesture176
    from r066 import hold66
    actions=p['actions']
    hands=sorted(p['fingering']['assignments'],key=lambda n:n['tick'])
    lookup={(f['tick'],f['pitch']):j for j,f in enumerate(hands) if f['hand']=='R'}
    keep=(p['round024'].get('join29') or {}).get('keep')
    groups=defaultdict(list)
    for k,n in enumerate(actions):
        if n['hand']!='R':
            continue
        kind=n['kind']
        if kind in ('spread','division','place'):
            kind='grip'
        elif not (kind in ('tremolo','strand') or kind.startswith(('diminution-','voice-'))):
            continue
        groups[n['i'],kind].append(k)
    for (i,kind),indices in groups.items():
        if len(indices)<2 or i in p['round024']['omit']:
            continue
        s=p['structure'][i]
        line=p['voicelines'][i]
        flow=line.get('flow54')
        if (s['part'] or s['role'] not in ('_','53','6','63') or
                line.get('ending54') or line.get('pickup174') or
                (keep is not None and s['event']>=keep-1)):
            continue
        if kind=='tremolo' and (not flow or flow.get('reply164')):
            continue
        indices.sort(key=lambda k:actions[k]['on'])
        rows=gesture176.vector(p,indices)
        keys=[r[2] for r in rows]
        if gesture176.alternating(keys):
            continue
        forbidden=locked(flow)
        ticks=lambda ms:ceil(ms*960000/rows[0][8])
        start,stop=rows[0][6],sum(rows[0][6:8])
        for j,(k,r) in enumerate(zip(indices[:-1],rows)):
            a,b,m=r[:3]
            h=lookup.get((a,m))
            if h is None or 'transfer' in hands[h] or b!=hands[h]['end'] or a in forbidden:
                continue
            u,v,x=rows[j+1][:3]
            if (not start<=a<u<stop or u-a<ticks(48) or u-a>ticks(450)
                    or u-b>ticks(70) or m==x or u in forbidden):
                continue
            # Preserve small alternating ornaments embedded in a longer line.
            if any(gesture176.alternating(keys[q:q+4]) for q in range(max(0,j-2),min(j+1,len(keys)-3))):
                continue
            consonant=m%12 in s['pcs'] and x%12 in s['pcs']
            sweep=False
            if j+2<len(rows):
                t,w,y=rows[j+2][:3]
                sweep=(consonant and y%12 in s['pcs'] and len({m,x,y})==3
                       and max(m,x,y)-min(m,x,y)<=12 and ticks(48)<=t-u<=ticks(240)
                       and t-a<=ticks(400) and t not in forbidden)
            # A moving voice only brushes its neighbor. A chord tone can
            # remain under two later plucks until that finger is needed.
            if sweep and not uniform:
                target=min(v,w,t+ticks(108),a+ticks(430))
                tag='chord'
                threshold=t+ticks(26)
            else:
                if kind=='grip' and not consonant:
                    continue
                span=26 if uniform else min(85 if consonant else 32,
                         (.48 if consonant else .19)*(u-a)*r[8]/960000)
                target=min(v-ticks(6),u+ticks(span))
                tag='roll' if kind in ('grip','tremolo') else 'line'
                threshold=u+ticks(10)
            bound=reach(hands[h],hands[h+1:],min(target,stop-ticks(68)),ticks)
            if bound<threshold or bound-b<ticks(14):
                continue
            if hold66.occupies_anchor([(a,m,b,bound)],start,stop):
                continue
            yield k,r,(a,bound,*r[2:]),tag


def anchors(base, first):
    # A different duration alters the next attack forecast, even when the
    # newly drawn grip is the same. Retain only the already planned attack
    # of an otherwise identical block or spread near its score position.
    from collections import Counter
    rows=defaultdict(list)
    for row in base['actions']:
        if row['i']>first and row['kind'] in ('place','spread','cadence-octave'):
            key=(row['kind'],row['hand'],row['m'])
            rows[row['i']].append((key,round(960*row['on'])))
    result={}
    for i,notes in rows.items():
        counts=Counter(k for k,_ in notes)
        result[i]={k:t for k,t in notes if counts[k]==1}
    return result


def restore(events, prior, ticks):
    if not prior:
        return events
    out=[]
    for t,u,m,h,g,req in events:
        at=prior.get((g,h,m),t)
        if abs(at-t)>ticks or u<=at:
            at=t
        out.append((at,u,m,h,g,req))
    return out


def apply(p,i,events):
    state=pending.get()
    if state is None:
        return events
    plan,prior=state
    events=restore(events,prior.get(i),p.kb.ticks(.018))
    if i not in plan:
        return events
    targets=plan[i]
    out=list(events)
    for (a,b,m,kind),new in targets.items():
        for j,(t,u,k,h,g,req) in enumerate(events):
            if h=='R' and (t,u,k,g)==(a,b,m,kind):
                out[j]=(t,new,k,h,g,req)
                break
        else:
            return events
    flow=p.log[-1].get('flow54')
    if flow:
        from r064 import guide64
        if guide64.voices([e for e in out if e[3]=='R'],p.env.path[i],p.a,p.b)!=flow['parts64']:
            return events
    p.log[-1]['hold181']=[(a,m,b,end) for (a,b,m,_),end in targets.items()]
    return out


def rehearse(read,args,kw,base,slots,adapter):
    if (base['instrument']!='harpsichord' or not base['voicelines']
            or len(base['voicelines'])!=len(base['structure'])
            or base['round024']['sha256'] in preserved() or pending.get() is not None):
        return base
    from r174.pickup import drafts
    import reader,voice15
    entries=list(supported(base,offers(base)))
    if entries:
        entries=compatible(base,entries)
    if not entries:
        return base
    edits={k:(x,y) for k,x,y,_ in entries}
    plan=defaultdict(dict)
    for x,y in edits.values():
        plan[x[5]][x[:4]]=y[1]
    prior=pending.set((plan,anchors(base,min(plan))))
    try:
        with reader._LOCK,drafts.drafts(slots,False):
            trial=read(*args,**kw)
            reason=adapter.check(base,trial,edits,[list(edits)],marker='hold181')
            if reason is None:
                adapter.log('held181',[(k,tag,y[1]-x[1])for k,x,y,tag in entries])
                return trial
            adapter.log('blocked181',reason)
    except (AssertionError,ValueError,voice15.Blocked,IndexError,KeyError) as exc:
        adapter.log('declined181',type(exc).__name__,str(exc)[:70])
    finally:
        pending.reset(prior)
    return base


def supported(p, entries):
    """Keep the moving voices recognizable from the actual occupied keys."""
    from r064 import guide64
    live={}
    for item in entries:
        k,old,new,_=item
        i=old[5]
        flow=p['voicelines'][i].get('flow54')
        if flow:
            if i not in live:
                live[i]={j:(round(n['on']*960),round(n['end']*960),n['m'],'R','',True)
                         for j,n in enumerate(p['actions']) if n['i']==i and n['hand']=='R'}
            notes=live[i]
            before=notes[k]
            notes[k]=(*new[:3],'R','',True)
            a,d=old[6:8]
            if guide64.voices(notes.values(),p['structure'][i]['voicing'],a,a+d)!=flow['parts64']:
                notes[k]=before
                continue
        yield item


def compatible(p, entries):
    """Avoid forcing a new fingering when a crowded roll can keep fewer keys."""
    import keyaudit, reader, substitution15
    notes,tempo,ppq=keyaudit.decode(reader.verified24(p))
    original={(n['tick'],n['pitch'],n['track']):n for n in p['fingering']['assignments']}
    for _ in range(3):
        changes={(x[0],x[2],2):y[1] for _,x,y,_ in entries}
        planned=sorted((a,changes.get((a,m,h),b),m,h) for a,b,m,h in notes)
        if not keyaudit.scan(planned,tempo,ppq)['passed']:
            break
        witness=substitution15.solve(planned,tempo,ppq)
        if not witness['passed']:
            break
        changed=[]
        for n in witness['assignments']:
            key=n['tick'],n['pitch'],n['track']
            if dict(original[key],end=n['end'])!=n:
                changed.append(n['tick'])
        if not changed:
            return entries
        # A physical conflict can involve either the held or incoming finger.
        free=[e for e in entries if not any(e[1][0]<=t<=e[2][1] for t in changed)]
        if not free or len(free)==len(entries):
            break
        entries=free
    return []

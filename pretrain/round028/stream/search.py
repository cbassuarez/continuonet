"""Choose incoming fingers over the engine's pair constraint graph with a locked past."""
from material import handoff as h
from study import fingers15, keyaudit, substitution15, MS, note, decode, fingerprint


class Limited(Exception):
    pass


def solve_hand(rows,tempo,prefix,side,mutable):
    # Both overlapping finger intervals of a registered exchange are immutable.
    seq=sorted(((i,n) for i,n in h.segments(rows) if n['hand']==side),key=lambda p:note(p[1]))
    if not seq:
        return {}
    edges,last=fingers15._graph([note(r) for _,r in seq],keyaudit.clock(tempo),MS,1 if side=='R' else -1)
    live=[]
    states={(): (0,0,())}
    work=0
    for j,(owner,n) in enumerate(seq):
        old=n['finger']
        choices=fingers15.FINGERS if mutable and owner>=prefix and 'transfer' not in n else (old,)
        links=[(live.index(i),rule) for i,rule in edges[j] if seq[i][0]!=owner]
        keep=[k for k,v in enumerate(live) if last[v]>j]
        retain=last[j]>j
        future={}
        for key,(changes,cost,path) in states.items():
            hist=tuple(key[k] for k in keep)
            for f in choices:
                work+=1
                if work>160000:
                    raise Limited
                subtotal=cost
                for k,table in links:
                    value=table[key[k]][f]
                    if value<0:
                        break
                    subtotal+=value
                else:
                    nxt=hist+(f,) if retain else hist
                    item=(changes+(f!=old),subtotal,path+(f,))
                    if nxt not in future or item<future[nxt]:
                        future[nxt]=item
        if not future:
            return None
        if len(future)>4096:
            raise Limited
        live=[live[k] for k in keep]+([j] if retain else [])
        states=future
    result={}
    for (i,n),f in zip(seq,states[()][2],strict=True):
        if n['finger']!=f:
            assert mutable and i>=prefix and 'transfer' not in n
            result[i]=f
    return result


def preserved(before,after,prefix,mode):
    for i,(x,y) in enumerate(zip(before,after,strict=True)):
        if i<prefix or 'transfer' in x or mode=='fixed' or mode=='right' and x['hand']=='L':
            if x!=y:
                return False
        elif dict(x,finger=y['finger'])!=y:
            return False
    return len(before)==len(after)


def witness(before,after,tempo,start,prefix,mode,pause):
    assert preserved(before,after,prefix,mode)
    d=decode(after,tempo)
    if not keyaudit.scan(*d)['passed'] or not substitution15.verify(*d,after) or not h.physical(after,tempo):
        return None
    clock=keyaudit.clock(tempo)
    edits=[]
    for x,y in zip(before,after,strict=True):
        if x['finger']!=y['finger']:
            assert x['tick']>=start
            edits.append([x['tick']-start,x['pitch'],x['hand'],x['finger'],y['finger']])
    until=max(((clock(start+n[0])-clock(start))/MS for n in edits),default=0)
    return dict(ms=pause,edits=edits,last_ms=until,hash=fingerprint(after))


def run(parts,s):
    if None in parts:
        return dict(s,status='declined')
    a,b=parts
    prefix=len(a['rows'])
    rows,tempo,start=h.joined(a,b,0)
    lower=h.bound(a,b)
    reasons=sorted(set(q[1] for q in lower))
    if lower:
        reasons.append('largest '+lower[0][1])
    audit=keyaudit.scan(*decode(rows,tempo))
    s['zero']=dict(keys=audit['passed'],violations=audit['violations'][:2],
                   assigned=substitution15.verify(*decode(rows,tempo),rows),
                   pressure=reasons,bound_ms=lower[0][0]/MS if lower else 0)
    if any(s[k]['failures'] for k in ('first','second')):
        return dict(s,status='segment rejection')
    accepted={}
    rejected=set()
    first_key=None
    for delay in range(81):
        rows,tempo,start=h.joined(a,b,MS*delay)
        d=decode(rows,tempo)
        if not keyaudit.scan(*d)['passed']:
            continue
        if first_key is None:
            first_key=delay
        if substitution15.verify(*d,rows):
            fixed=witness(rows,rows,tempo,start,prefix,'fixed',delay)
            assert fixed
            for method in ('fixed','right','both'):
                accepted.setdefault(method,fixed)
            break
        if 'right' in accepted:
            continue
        try:
            right=solve_hand(rows,tempo,prefix,'R',True)
            if right is None:
                rejected.add('no right witness')
                continue
            left=solve_hand(rows,tempo,prefix,'L',False)
            if left is None:
                rejected.add('fixed left conflict')
                if 'both' in accepted:
                    continue
                left=solve_hand(rows,tempo,prefix,'L',True)
            if left is None:
                rejected.add('no left witness')
                continue
        except Limited:
            rejected.add('cap')
            continue
        edits={**right,**left}
        candidate=[dict(r,finger=edits[i]) if i in edits else r for i,r in enumerate(rows)]
        mode='both' if left else 'right'
        test=witness(rows,candidate,tempo,start,prefix,mode,delay)
        if not test:
            rejected.add('verifier')
            continue
        accepted.setdefault(mode,test)
        if mode=='right':
            accepted.setdefault('both',test)
    available={k:v['ms'] for k,v in accepted.items()}
    if available.get('fixed')==0:
        status='unchanged'
    elif available.get('right')==0:
        status='right only'
    elif available.get('both')==0:
        status='both allowed'
    elif 'fixed' in available:
        status='delay only'
    elif 'right' in available:
        status='delay and right'
    elif 'both' in available:
        status='delay and both'
    else:
        status='unresolved'
    return dict(s,status=status,first_key_ms=first_key,offers=accepted,rejections=sorted(rejected))

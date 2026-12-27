"""Retain commitments while rehearsing the same passage with a new 6/3 grip."""

def remember(state,base):
    state.cut=min(r['start']for r in state.targets.values())
    state.earlier={(r['tick'],r['pitch']):r['end'] for r in base['fingering']['assignments']
                   if r['tick']<state.cut and r['track']==2}
    state.octaves={(r['i'],r['m']):round(r['on']*960)
                   for r in base['actions']if r['kind']=='cadence-octave'}
    return state

def octave(i,m,a):
    from r080.arrival80 import _ACTIVE
    s=_ACTIVE.get()
    return s.octaves.get((i,m),a)if s is not None else a

def preserve(r,i,window,promised,fixed):
    """Keep original releases before the first change and on held notes.

    This runs in the finger solver, before a slot contributes any feedback.
    Never create an attack, resurrect a key, or extend a lift into another
    press. The ordinary collision and fingering checks have the last word.
    """
    from r080.arrival80 import _ACTIVE
    s=_ACTIVE.get()
    if s is None or r.a>s.cut:return
    row,kb=r.log[-1],r.kb
    for n in window:
        a,m,u=n['a'],n['m'],n['u']
        if n['hand']!='R' or a>=s.cut or u<=r.a:continue
        old=s.earlier.get((a,m))
        if old is None:continue
        end=min(old,r.b)
        if end==u or end<=r.a or end<promised.get((a,m),0):continue
        if (end<u and u==r.b and m in fixed or row.get('handoff',{}).get('release')==u or
                row['action']=='bind' and m==row['keys'][-2]and r.b-u<=55):continue
        if end>u and (kb.keys.get(m) is not n or end>r.b):continue
        row.setdefault('keep82',[]).append([a,m,u,end])
        n.update(u=end,off=kb.abs(end))

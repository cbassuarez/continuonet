"""Preserve a real finger exchange when a held sound is cut after it."""
def matches(row,change,notes,clock,unit,tempo):
    """Check the original midpoint and the shortened contact, at native ticks."""
    from substitution15 import _slot
    a,b,m,h=row
    span=change.get('source114')
    if type(span)is not int or h!=2 or not clock(b)-clock(a)<span<2*(clock(b)-clock(a)):return False
    x,y=change['start'],change['end']
    if not (type(x)is type(y)is int and a<x<y<b):return False
    # The source conductor need not extend past the cut. Its midpoint must
    # lie within the performed part. Check both the original exchange width
    # and the 140 ms reserves on the shortened release.
    chosen=_slot(row,clock,unit,tempo,clock(a)+span//2)
    if chosen!=(x,y):return False
    return not any(track==2 and clock(x)-35*unit<clock(t)<=clock(y)+35*unit for t,u,p,track in notes)

def retain(original,short,cut,clock,unit,tempo):
    """Only a verified source note crossing the cut can lend its elapsed span."""
    if not any('transfer'in n and n['end']>cut for n in original):return
    import substitution15 as sub
    def key(n):return n['tick'],n['end'],n['pitch'],n['track']
    full=sorted(map(key,original))
    kept=sorted(map(key,short))
    source=sub._options(full,clock,unit,tempo)
    durations={n[:1]+n[2:]:clock(n[1])-clock(n[0])for j,n in enumerate(full)if
               n[1]>cut and source.get(j) is not None and
               source[j]==sub._slot(n,clock,unit,tempo)}
    for n in short:
        if 'transfer'not in n or n['end']!=cut:continue
        v=durations.get((n['tick'],n['pitch'],n['track']))
        if v is None:continue
        change=dict(n['transfer'],source114=v)
        if matches(key(n),change,kept,clock,unit,tempo):n['transfer']=change

"""Release an optional upper doubling on the first instant of the new bass."""
def cuts(base,targets):
    from r043 import rehearse43
    if not rehearse43.fresh():return {}
    result={}
    for i,r in targets.items():
        cut=r['start']
        for n in base['fingering']['assignments']:
            if n['track']!=2 or not n['tick']<cut<n['end'] or n['pitch']%12!=r['low']%12:continue
            transfer=n.get('transfer')
            if transfer and transfer['end']>=cut:continue
            result.setdefault((n['tick'],n['pitch']),cut)
    return result

def bass(t,m,stop):
    from r080.arrival80 import _ACTIVE
    state=_ACTIVE.get()
    return state.bass.get((t,m),stop)if state is not None else stop

def expected(row,changes):
    if row['track']!=2:return row
    end=changes.get((row['tick'],row['pitch']))
    return dict(row,end=end)if end is not None else row
def confirm(before,after,targets,changes):
    """Only a still-future release of a note which crossed the change may differ."""
    by_start={(x,m):u for x,u,m,h in after if h==2}
    used={}
    for x,u,m,h in before:
        if h!=2 or (x,m)not in changes:continue
        cut=changes[(x,m)]
        if by_start.get((x,m))==cut:
            used[(x,m)]=cut
            target=next(t for t in targets.values()if t['start']==cut)
            target.setdefault('released',[]).append([x,m,u,cut])
    return used

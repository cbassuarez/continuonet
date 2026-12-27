"""A written arrival on the local fifth can be a last chord in its own right."""

def fifth(p,root):
    """Recognized, terminal, in root position, with an actual written choice of third."""
    k=len(p['structure'])-1
    s=p['structure'][k]
    tr=p['round024']
    b=s['b']%12
    if (k<1 or tr['mode']!='cadence' or b!=(root+7)%12 or s['part'] or
        s['role']!='53' or 3 not in s['degrees']):return
    triad={(x-b)%12 for x in s['voicing']}
    third=(s['degrees'][3]-b)%12
    if (third not in (3,4) or triad!={0,third,7} or len(s['voicing'])!=3
            or s['degrees'][3]not in s['must']):return
    # The primary tonus stays fixed. A raised third does not select a new key.
    degree='V'if third==4 else 'v'
    rows=[v for v in tr['details'].get('approaches',())if v['slot']==k-1]
    if rows:
        if len(rows)!=1:return
        row=rows[0]
        if (row.get('faults') or row['event']!=s['event'] or row['degree']!=degree or
                row['local_pc']!=b or row['primary']!=p['key']):return
        if row['family']in ('sixth','retained-seventh'):
            return (b,third,row['family'])
    if any(r['level']=='terminal' and r['arrival']==k and r['kind']in ('phrygian','half')
           and r.get('third')==third for r in p['cadential'].get('cadences',())):
        return (b,third,'half')

def check(before,after,ns):
    """Retain the same third through the first fifth of the arrival and its final ring."""
    from r029.join29 import require
    key=before['key']
    root=('C D EF G A B'.index(key[0])+key.count('#')-key.count('b'))%12
    target=fifth(before,root)
    if not target:return
    require(fifth(after,root)==target,'changed local destination')
    s=after['structure'][-1]
    require(s['voicing']==before['structure'][-1]['voicing'],'changed final inversion')
    b,third,family=target
    start=round(s['t']*960)
    mark=start+round(s['d']*960)//5
    upper={(m-b)%12 for t,u,m,h in ns if h==2 and t<=mark<u}
    require(third in upper and 7-third not in upper and
            any(t==start and m==s['b'] and h==0 for t,u,m,h in ns),'late or wrong local third')
    require(not any((m-b)%12==7-third and h==2 and u>start for t,u,m,h in ns),
            'conflicting local third')
    return dict(pc=b,third=third,family=family)

def prepare(base,offer,target):
    """Last resort before first play. Reserve a different finger for the preceding release."""
    from r043 import rehearse43
    from r024.fixed24 import constrain
    import keyaudit,legacy06,substitution15
    if not rehearse43.fresh() or target['slot']<1:return
    cut=target['start']
    low=round(960*base['structure'][target['slot']-1]['t'])
    rows=base['fingering']['assignments']
    position=max((r['tick']for r in rows if low<=r['tick']<cut and r['track']==2),default=None)
    if position is None:return
    previous=[r for r in rows if r['tick']==position and r['track']==2]
    if len(previous)!=1 or previous[0]['end']>cut or 'transfer'in previous[0]:return
    old=previous[0]
    dec=keyaudit.decode(legacy06.encode(offer))
    w=constrain(base,offer,dec,position)
    if not w or not substitution15.verify(*dec,w['assignments']):return
    def prior(rs):
        return sorted((r['tick'],r['end'],r['track'],r['pitch'],r['finger'],str(r.get('transfer')))
                      for r in rs if r['track']!=2 or r['tick']<position)
    if prior(w['assignments'])!=prior(rows):return
    nearby=[r for r in w['assignments']if position<=r['tick']<cut and r['track']==2]
    if len(nearby)!=1:return
    new=nearby[0]
    if old['finger']==new['finger']or dict(new,finger=old['finger'])!=old:return
    offer['fingering']=w
    return dict(tick=position,stop=old['end'],pitch=old['pitch'],before=old['finger'],after=new['finger'])

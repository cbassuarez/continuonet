"""Validate an articulated release in the new harmony, after the cut."""
def allow(base,proposal,targets,before,after):
    from r043 import rehearse43
    if not rehearse43.fresh():return {}
    from r034.commit34 import promises
    i=min(targets)
    target=targets[i]
    row=proposal['voicelines'][i]
    turn=row.get('continuation86')
    if not turn or row['action']not in ('line','bind'):return {}
    slot=base['structure'][i]
    start,end=target['start'],target['join']
    x,m=turn['onset'],turn['pitch']
    if x>=start or m%12 not in (slot['degrees'][3],slot['degrees'][6]):return {}
    old=next((n for n in base['fingering']['assignments']
              if n['tick']==x and n['track']==2 and n['pitch']==m),None)
    if not old or old.get('transfer',{}).get('end',-1)>=start:return {}
    u=old['end']
    if not start<u<=end or (x,u,m,2)not in before:return {}
    lift=next((b for a,b,p,h in after if h==2 and a==x and p==m),None)
    if not lift or not start<lift<u or lift!=turn['lift']:return {}
    if lift<promises(base['voicelines'][:i]).get((x,m),0):return {}
    limit=round(min(.20*(end-start),80*960000/base['trajectory'][slot['event']]['mpb']))
    if lift<start+limit:return {}
    attacks={a for a,b,p,h in after if h==2 and p==m and lift<a<end}
    if not set(turn['returns'])<=attacks or not turn['returns']:return {}
    target['reattacked']=dict(tick=x,pitch=m,old=u,end=lift,returns=turn['returns'])
    return {(x,m):lift}

def retry(player,issue,blocked):
    if issue['hand']!='R':return False
    tick=issue['tick']
    for i in range(len(player.log)-1,-1,-1):
        if i in blocked:continue
        row=player.log[i]
        r=row.get('continuation86')
        if not r or not r['lift']<=tick<=player.bounds15[i]:continue
        if row.get('action')not in ('line','bind'):continue
        blocked.add(i)
        return True
    return False

"""Protect a sounding seventh and the leading voice in a compound-meter reading."""
import cadence9


def preference(env,k,arrival):
    # The upper voices can rotate together at 763 -> 853. If the originally
    # sampled V carried a leading voice to the tonic, preserve that function
    # in the new register before minimizing travel at the following grip.
    old=env.path[k]
    a,b=env.sl[k-1:k+1]
    def leading(u,v):
        return any(row[0]=='cantizans' for row in cadence9.motions(a,b,u,v))
    wanted=leading(env.path[k-1],old)
    def cost(v):
        return (wanted and not leading(arrival,v),sum(abs(m-n) for m,n in zip(v,old)))
    return cost


def lengthen(player,i,bed,events):
    # If a seventh is ornamented and restruck, give the actual returning
    # contact enough time with its support. Only a fresh stationary key is
    # eligible. Do this before committing, fingering and collecting history.
    e=player.env
    if i+1>=len(e.sl):return events
    a,b=e.sl[i:i+2]
    if set(a.degrees)!={7,6,3} or set(b.degrees)!={8,5,3}:return events
    common=[m for m in e.path[i] if m%12==b.b%12 and m in e.path[i+1]]
    if len(common)!=1:return events
    m=common[0]
    contacts=[n for n in player.held+bed.notes if n['hand']=='R' and n['a']<player.b and n['u']>player.a]
    starts={n['a'] for n in contacts if n['m']==m and n['u']>=player.b}
    if not starts or not any(n['m']==m and n['a']<max(starts) for n in contacts):return events
    x=max(starts)
    down=[n for n in contacts if n['a']<=x<n['u']]
    if sorted(n['m'] for n in down)!=list(e.path[i]):return events
    stop=x+player.kb.ticks(.080)+1
    if stop>player.b-player.kb.ticks(.085) or any(x<n['a']<stop for n in contacts):return events
    short=[n for n in down if n['u']<stop]
    if len(short)!=1:return events
    n=short[0]
    if n['kind'] not in ('place','resolution','spread') or n['a']<player.a:return events
    if any(q['a']>x and q['m']==n['m'] for q in contacts):return events
    if not any(q['bass'] and q['a']<=x and q['u']>=stop for q in bed.notes):return events
    out=[]
    for t,u,pitch,hand,kind,must in events:
        if (t,u,pitch,hand,kind)==(n['a'],n['u'],n['m'],'R',n['kind']):
            player.log[-1]['support56']=[pitch,u,stop]
            u=stop
        out.append((t,u,pitch,hand,kind,must))
    return out

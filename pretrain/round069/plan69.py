"""Give a moving hand a chance to realize an inflection in its actual context."""
from contextvars import ContextVar
from functools import wraps

choice=ContextVar('part69',default={})

def reserve(env,earlier):
    """Respect a previously scheduled clock when anticipating a stationary key."""
    if earlier is not None:return earlier
    plan=choice.get().get('bassClock')
    if plan and len(plan)==len(env.score):return plan
    return None

def sites(p):
    from . import brush69
    from r054.support54 import windows,tick
    # A crossing already prepared earlier needs no anticipation when
    # a division brings it back just before the chord changes.
    voices=p['voicelines']
    sl=p['structure']
    rows=p['fingering']['assignments']
    for i,s in enumerate(sl[:-1]):
        if s['role']!='7'or set(s['degrees'])!={7,6,3}:continue
        b=sl[i+1]
        if (b['b']!=s['b']-1 or set(b['degrees'])!={8,5,3} or windows(rows,s)):continue
        t=tick(b['t'])
        keep=[n for n in rows if n['track']==2 and n['tick']<t<n['end'] and
              n['pitch']%12==b['b']%12 and n['pitch']in s['voicing']]
        if len(keep)!=1:continue
        bass=[n for n in rows if n['track']==0 and n['pitch']==s['b'] and n['tick']==tick(s['t'])]
        if len(bass)==1 and keep[0]['tick']>=bass[0]['end']:
            yield ('prepare',i,keep[0]['tick'])
    for i,v in enumerate(voices):
        f=v.get('flow54')
        if not f or f['mode']!='wave':continue
        s=sl[i]
        mpb=p['trajectory'][s['event']]['mpb']
        a,b=tick(s['t']),tick(s['t']+s['d'])
        times,seq=f['times'],f['pitches']
        for j in brush69.windows(times,seq,f,mpb,a,b):
            if brush69.fit(p['seed'],s['event'],j,times,seq,mpb):
                yield ('sweep',i,j)

def kept(p,q,request):
    from r054.support54 import tick
    from r055 import guard55
    from r029.join29 import MS
    kind,i,j=request
    if any(p[k]!=q[k]for k in ('bass','structure','registration')):return False
    earlier,now=[piece['fingering']['assignments']for piece in (p,q)]
    if len(earlier)!=len(now):return False
    voice=q['voicelines'][i]
    if kind=='prepare':
        if any(x['mpb']!=y['mpb']for x,y in zip(p['trajectory'],q['trajectory'],strict=True)):return False
        mark=voice.get('meet69')
        if not mark or mark['original']!=j:return False
        before=dict(pitch=mark['pitch'],tick=mark['original'],track=2)
        def same(x,y):
            if not all(x[k]==v for k,v in before.items()):return x==y
            return dict(x,tick=mark['played'])==y
        if not all(same(x,y)for x,y in zip(earlier,now,strict=True)):return False
        if min(guard55.coverage(q,i))<80*MS:return False
    else:
        f=voice.get('flow54',{})
        if f.get('brush69',{}).get('index')!=j:return False
        old=p['voicelines'][i]['flow54']
        if old['times'][j:j+9]!=f['brush69']['before'] or old['pitches'][j:j+9]!=f['brush69']['original']:return False
        x,z=f['times'][j],f['times'][j+8]
        s=q['structure'][i]
        y=tick(s['t']+s['d'])
        def stable(values):
            return [(r['tick'],r['end'],r['pitch'],r['track'])for r in values
                    if r['track']!=2 or r['tick']<x or z<r['tick']<y]
        if stable(earlier)!=stable(now):return False
        for v,w in zip(p['voicelines'],q['voicelines'],strict=True):
            lead=v.get('flow54',{});other=w.get('flow54',{})
            if any(len(lead.get(key,()))!=len(other.get(key,())) for key in ('extra62','times')):return False
            if v.get('ending54',{}).get('mode')!=w.get('ending54',{}).get('mode'):return False
    # Keep the feedback from what the player really heard, provided it
    # preserves the scheduled bass through the end of this performance.
    time=0
    for event,x,y in zip(p['bass'],p['trajectory'],q['trajectory'],strict=True):
        time+=(x['mpb']-y['mpb'])*event[2]
        if abs(time)>2500:return False
    return True

def voiced(read):
    @wraps(read)
    def call(*args,**kw):
        p=read(*args,**kw)
        taken={}
        for request in sites(p):
            if request[0]in taken:continue
            selected={**taken,request[0]:request[1:]}
            if request[0]=='prepare':
                selected['bassClock']=tuple(int(m['mpb'])for m in p['trajectory'])
                slot=request[1]+1
                selected['spread']=[(n['m'],round(n['on']*960))for n in p['actions']
                                    if n['i']==slot and n['kind']=='spread'and n['hand']=='R']
            token=choice.set(selected)
            try:
                q=read(*args,**kw)
                if kept(p,q,request):
                    taken=selected
                    p=q
            except (ValueError,AssertionError):
                continue
            finally:choice.reset(token)
        return p
    return call

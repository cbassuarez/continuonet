"""Choose textures in one solver, keeping only complete, physically verified proposals."""
from functools import wraps
import numpy as np
import keyaudit
from . import flow54,ending54,closing54
from r024.ledger24 import evidence
from r029.join29 import require
from r042 import memory42
from r043 import rehearse43

def spans(p,request,limit,forced):
    trace=p['round024']
    locked=memory42.protected(p)
    eligible={}
    for i,s in enumerate(p['structure'][:-1]):
        j=s['event']
        if (j>=limit or i in trace['omit'] or j in locked or s['part'] or s['role'] not in ('_','53','6') or
                s['d']!=p['bass'][j][2] or s['d']<(1 if forced else 2.5)):continue
        eligible[j]=s
    n=request.get('count')
    for start in ([request['event']] if 'event' in request else sorted(eligible)):
        run=[]
        for j in range(start,start+(n or 4)):
            if j not in eligible:break
            run.append(eligible[j])
        if n and len(run)!=n or len(run)<(1 if forced else 2):continue
        if not forced and (len({tuple(sorted(s['pcs'])) for s in run})<2 or sum(s['d'] for s in run)<6):continue
        periods=[p['trajectory'][s['event']]['mpb']/1e6 for s in run]
        if sum(s['d']*t for s,t in zip(run,periods))<(1.9 if forced else 4):continue
        compound=str(p.get('time_signature')) in ('6/8','12/8','9/8')
        rates=[4,6,8] if not compound else [4,8,6]
        valid=[k for k in rates if min(periods)/k>=.097 and max(periods)/k<=.204
               and all(round(k*s['d'])>=6 for s in run)]
        if not valid:continue
        # Prefer the learned quarter subdivision for the four-strike figure.
        # Faster crossings and the other cycles are editorial.
        if request['mode']=='wave' and 4 in valid:
            rate=4
        else:
            rate=min(valid,key=lambda k:abs(sum(periods)/len(periods)/k-.129))
        bridge=request.get('bridge')
        if bridge and (len(run)<2 or run[1]['beat'] or run[0]['b']==run[1]['b']):continue
        yield dict(event=start,count=len(run),mode=request['mode'],rate=rate,bridge=bridge)


def verify(base,p,flow,ending,request):
    import reader,substitution15
    from r029 import join29
    from r044 import back44
    trace=p['round024']
    data=reader.verified54(p)
    ns,tempo,ppq=raw=keyaudit.decode(data)
    require(keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,p['fingering']['assignments']),
            'fingering or travel')
    require(all(base[k]==p[k] for k in ('expanded','key','bass','meter','seed','instrument','registration')),
            'changed written bass or registration')
    require(not back44.lost(p,{m for m in back44.motions(base) if back44.physical(base,m)}),'lost cadence')
    join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
    time=keyaudit.clock(tempo)
    def ms(t,u):return (time(u)-time(t))/960000
    marks={}
    keep=(request or {}).get('keep')
    if request is not None:
        hand=trace['join29']
        prior=base['round024']['join29']
        require(hand['before']==prior['before'] and hand['keep']==keep,'incoming hand')
        body=hand['after']['body']
        origin=body['starts'][-1]
        if not flow:
            def retained(h):
                body=h['after']['body']
                cut=body['starts'][-1]+round(p['structure'][-1]['t']*960)
                return [r for r in body['physical']['rows'] if r['tick']<cut or r['track']!=2]
            require(hand['pause_ms']==prior['pause_ms'] and hand['edits']==prior['edits']
                    and retained(hand)==retained(prior),'changed prior hand')
        physical={(r['tick']-origin,r['end']-origin,r['pitch']) for r in body['physical']['rows'] if r['track']==2}
    def check(row,s):
        played={(a,m):b for a,b,m,h in ns if h==2}
        for t,m in zip(row['times'],row['pitches'],strict=True):
            end=played.get((t,m))
            cross=row.get('outgoing') or {}
            if cross.get('kind')=='neighbor' and t==cross['left']:
                require(end is not None and t<round(960*(s['t']+s['d']))<end,'unheard crossing')
            else:
                require(end is not None and end>t and end<=round(960*(s['t']+s['d'])),'lost attack')
            if request is not None:require((t,end,m) in physical,'lost hand')
    if flow and flow['mode']=='elide':
        from . import link54
        marks['link']=link54.verify(p,ns,ms,physical if request is not None else None)
    elif flow:
        events=range(flow['event'],flow['event']+flow['count'])
        bridge=None
        seen=[]
        seq=[]
        for v,s in zip(p['voicelines'],p['structure'],strict=True):
            part=v.get('flow54')
            if not part:continue
            check(part,s)
            j=s['event']
            require(j in events and (not keep or j<keep),'roll crossed a cut')
            a,b=round(960*s['t']),round(960*(s['t']+s['d']))
            actual=[(t,m) for t,u,m,h in ns if h==2 and a<=t<b]
            link=part.get('incoming')
            if link:
                left,m=link['left'],link['m']
                crossing=[r for r in ns if r[3]==2 and r[0]==left]
                require(len(crossing)==1 and actual and len(seq)>=2,'missing bridge')
                prev,prev_end,pitch,_=crossing[0]
                require(any(k==a and h==0 for k,b,q,h in ns),'no bass under bridge')
                next_at,next_pitch=actual[0]
                require(s['beat']==0 and next_pitch==m and left<a<next_at,'broken link')
                if link['kind']=='neighbor':
                    require(seq[-2][1]==m and abs(pitch-m) in (1,2) and a<prev_end<next_at,'broken turn')
                else:
                    require(m==pitch and prev_end<a and ms(prev_end,next_at)>=49,'repeat reset')
                bridge=dict(link,bar=a,off=prev_end,returned=next_at,slot=v['slot'])
            cross=part.get('outgoing') or {}
            require(actual==list(zip(part['times'],part['pitches'])) and
                    all(m%12 in s['pcs'] or t==cross.get('left') for t,m in actual) and
                    set(s['voicing'])<=set(part['pitches']),'changed arpeggio')
            require(part['from_pitch']==(seq[-1][1] if seq else None),'lost direction')
            seq.extend(actual)
            seen.append(j)
        require(seen==list(events),'incomplete roll')
        gaps=[ms(t,u) for (t,m),(u,n) in zip(seq,seq[1:])]
        require(bool(bridge)==bool(flow['bridge']),'lost elision')
        require(77<=min(gaps) and max(gaps)<=236 and all(m!=n or bridge and
                bridge['kind']=='repeat' and t==bridge['left'] for (t,m),(_,n) in zip(seq,seq[1:])),
                'interrupted roll')
        marks['roll']=dict(flow,seam=bridge,attacks=len(seq),span=ms(seq[0][0],seq[-1][0]),gaps=[min(gaps),max(gaps)])
    if ending:
        v,s=p['voicelines'][-1],p['structure'][-1]
        r=v.get('ending54')
        require(keep is None and r and r['mode']==ending,'no closing gesture')
        check(r,s)
        a=round(960*s['t'])
        attacks=[(t,m) for t,b,m,h in ns if h==2 and t>=a]
        if ending!='spread':require(r['times'][0]>a and r['pitches'][-1]==r['principal'] and
                all((t,m) in attacks for t,u,m in r['original']),'lost arrival')
        settle=r['times'][-1]
        held=[b for t,b,m,h in ns if t<=settle<b and ((h==2 and m in s['voicing']) or h==0)]
        require(len(held)>=4 and ms(settle,min(held))>=150,'no ringing chord')
        if not flow:
            before=keyaudit.decode(reader.verified54(base))
            def prefix(notes):
                return sorted((t,b,m,h) for t,b,m,h in notes if h!=2 or t<a)
            require(before[1:]==raw[1:] and prefix(before[0])==prefix(ns),'changed approach or lower contacts')
            old=sorted((t,b,m) for t,b,m,h in before[0] if h==2 and t>=a)
            if ending=='spread':
                require(sorted((b,m) for t,b,m,h in ns if h==2 and t>=a)==sorted((b,m) for t,b,m in old)
                        and min(t for t,m in attacks)==old[0][0],'lost terminal chord')
            else:
                require([(t,m) for t,b,m in old]==[(t,m) for t,m in attacks if t<r['times'][0]],'changed first attack')
            def prior(piece):
                return [r for r in piece['fingering']['assignments'] if r['tick']<a or r['track']!=2]
            require(prior(base)==prior(p),'earlier fingers changed')
        marks['ending']=dict(mode=ending,added=0 if ending=='spread' else len(r['times']),slot=v['slot'],settle_ms=ms(a,settle),
                             ring_ms=ms(settle,min(held)))
    return marks


def choose(base,stroke,ending,request):
    seed=base['seed']
    forced=stroke is not None
    trace=base['round024']
    limit=(request or {}).get('keep')
    n=len(base['bass'])
    if forced:
        require(type(stroke) is dict and not stroke.keys()-{'event','count','mode','bridge'},'Unknown rolling instruction')
        require(stroke.get('bridge') in (None,'neighbor','repeat'),'Unknown bar crossing')
        j,k=stroke.get('event',0),stroke.get('count',1)
        require(type(j) is int and 0<=j<n and type(k) is int and 1<=k<=min(16,n-j),'Invalid roll span')
    u,v,w=np.random.default_rng([seed,540054]).random(3)
    roll=None
    if forced and stroke['mode']!='elide' or (not forced and ending is None and base['instrument']=='harpsichord' and u<.18):
        kind=flow54.MODES[0 if v<.58 else 1 if v<.74 else 2 if v<.86 else 3]
        bridge='neighbor' if u<.035 else 'repeat' if u<.069 else None
        roll=next(spans(base,stroke or dict(mode=kind,bridge=bridge),limit or n,forced),None)
    if (forced and stroke['mode']=='elide') or (not forced and not roll and ending is None and .18<=u<.26):
        events=[stroke['event']] if forced and 'event' in stroke else range(n-2)
        locked=memory42.protected(base)
        roll=None
        if forced:require(stroke.get('count',2)==2,'An elision connects two figures')
        for j in events:
            if j+1>=min(limit or n,n-1) or locked.intersection((j,j+1)):continue
            ix=[i for i,s in enumerate(base['structure']) if s['event'] in (j,j+1)]
            if len(ix)!=2 or set(ix)&set(trace['omit']):continue
            s,t=[base['structure'][i] for i in ix]
            if (s['b']==t['b'] or t['beat'] or s['d']<.75 or t['d']<.75 or
                any(x['role'] not in ('_','6','53') for x in (s,t)) or
                not set(s['voicing'])&set(t['voicing'])):continue
            bridge=(stroke or {}).get('bridge') or ('repeat' if v<.84 else 'neighbor')
            roll=dict(mode='elide',event=j,count=2,bridge=bridge)
            break
    close=None
    if limit is None and ending!='plain':
        if ending:close=ending
        elif not forced and n>=2:
            s=base['structure'][-1]
            length=s['d']*base['trajectory'][-1]['mpb']/1e6
            if length>=.72 and s['role'] in ('_','53') and len(base['structure'])-1 not in trace['omit']:
                root=('C D EF G A B'.index(base['key'][0])+base['key'].count('#')-base['key'].count('b'))%12
                if s['b']%12==root:
                    plain,spread,moving=closing54.forecast(base)
                    if w<spread and base['instrument']=='harpsichord':close='spread'
                    elif spread<=w<spread+moving:
                        # A single performance class covers all late movement.
                        # The relative amounts of elaboration remain editorial.
                        intensity=(w-spread)/moving
                        if intensity>.74 and length>=2 and base['instrument']=='harpsichord':close='combined'
                        elif intensity>.38 and length>=1.27:close='flourish'
                        else:close='neighbor'
    return roll,close


def compose(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,ending=None,**kw):
            stroke=kw.get('stroke')
            rolling=isinstance(stroke,dict) and stroke.get('mode') in (*flow54.MODES,'elide')
            if ending is not None:require(ending in ending54.MODES,'Unknown ending')
            if rolling:kw=dict(kw,stroke=None)
            explicit=rolling or ending is not None
            if not rehearse43.ordinary(kw):
                require(not explicit,'Use an ending or a continuous roll on an ordinary reading')
                return read(*args,**kw)
            with lock:
                base=read(*args,**kw)
                request=kw.get('continuation')
                roll,close=choose(base,stroke,ending,request)
                reason=[]
                plans=[]
                if (kw.get('florid')!=0 and (roll or close) and (not rolling or roll)
                        and (ending in (None,'plain') or close==ending)):
                    plans.append((roll,close))
                    if roll and close and not explicit:plans.extend([(roll,None),(None,close)])
                    if close in ('flourish','combined') and not explicit:plans.append((None,'neighbor'))
                result=base
                details={}
                for flow,last in plans:
                    try:
                        with flow54.plan(flow,last):
                            q=read(*args,**kw)
                        details=verify(base,q,flow,last,request)
                    except (ValueError,AssertionError) as exc:
                        reason.append(str(exc)[:110])
                    else:
                        result=q
                        break
                if explicit or plans:
                    trace=result['round024']
                    trace['performance54']=dict(wanted_roll=roll,wanted_end=close,reference=base['round024']['sha256'],explicit=explicit,
                        status='played' if details else 'plain' if ending=='plain' and not rolling else 'declined',
                        attempts=reason,**details)
                    trace['evidence']=evidence(result)
                return result
        return call
    return decorate

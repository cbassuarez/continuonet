"""Ask for the octave at the bottom of an exposed upper hand, before playing.

Opt-in opening experiment. Retain the original position on the final
reiteration and the first departure, then check the entire native schedule.
"""
from functools import wraps
from itertools import takewhile
from unittest.mock import patch

import decisions
import handoff
import inner_balance
import intent_hold
import play
import record
import voice15
from r063 import landing63


def exposure(base,end,lo):
    """Time the key below the octave outpowers the held bass by over 12 dB."""
    at=record.clock(base)[1]
    bass=base['structure'][0]['b']
    def holds(key,hand):
        return [(at(f['tick']/960),at(min(end,f['end']/960)))
                for f in base['fingering']['assignments'] if f['pitch']==key and
                f['hand']==hand and f['tick']/960<end]
    bottom=holds(bass,'L')
    if not bottom:return 0
    count=0
    ratio=10**1.2
    for start,stop in holds(lo,'R'):
        for a,b in bottom:
            onset=max(a,start)
            for k in range(1,int((min(b,stop)-onset)*40)+1):
                t=onset+(k-.5)/40
                p=inner_balance.power(lo,t-start)
                if p>10**-5.5 and p>ratio*inner_balance.power(bass,t-a):
                    count+=1
    return count


def opening(base):
    sl=base['structure']
    if not sl or base['instrument']!='harpsichord' or base['bpm']>90:return
    bass=sl[0]['b']
    head=list(takewhile(lambda s:s['b']==bass,sl))
    n=len(head)
    if n<4 or len(sl)<n+3:return
    grip=tuple(head[0]['voicing'])
    if len(grip)!=3:return
    lo,octave,third=grip
    if (lo!=bass+7 or octave!=bass+12 or third-bass not in (15,16)
            or not set(grip+(bass,lo+12))<=handoff.bank()[1].keys()):return
    for i,s in enumerate(head):
        if (s['event']!=i or s['text']!='_' or s['part'] or s['cycle'] or s['d']<3
                or tuple(s['voicing'])!=grip or set(s['pcs'])!={m%12 for m in grip}):return
    if sl[n]['part'] or sl[n]['cycle'] or sl[n]['event']!=n:return
    if any(a['m'] not in grip for a in base['actions'] if a['hand']=='R' and a['event']<n):return
    # The last repetition belongs to the exit. Do not use it as evidence.
    if exposure(base,sl[n-1]['t'],lo)<12:return
    return n,[(octave,third,lo+12)]*(n-1)+[grip,tuple(sl[n]['voicing'])]


def check(base,trial,n,wanted):
    if any(base[k]!=trial[k] for k in ('seed','expanded','bass','instrument','length','registration',
                                       'time_signature','bpm','key')):return False
    def choices(p):
        return [(r['mpb'],r['action'],r['mode']) for r in p['trajectory']]
    if choices(base)!=choices(trial):return False
    old,new=base['structure'],trial['structure']
    if old[n:]!=new[n:] or any(dict(s,voicing=g)!=t for s,t,g in zip(old[:n],new[:n],wanted)):
        return False
    end=round(old[n]['t']*960)
    def protected(p):
        return [f for f in p['fingering']['assignments'] if f['hand']=='L' or f['tick']>=end or f['end']>end]
    if protected(base)!=protected(trial):return False
    def tail(p):
        return [a for a in p['actions'] if a['hand']=='L' or a['event']>=n]
    if tail(base)!=tail(trial):return False
    keys=set()
    for a in trial['actions']:
        if a['hand']=='R' and a['event']<n:
            if a['m'] not in wanted[a['event']]:return False
            keys.add(a['event'])
    return keys==set(range(n))


def request(native,args,kw,base,n,wanted):
    original,follow,perform=decisions.grip_path,landing63.constrain,play.perform
    clock=[int(e['mpb']) for e in base['trajectory']]
    def fixed(*a,**params):
        if params.get('clock33') is None:params['clock33']=clock
        return perform(*a,**params)
    def draw(sl,home,seed,octaves=(),graph=None,excluded=None):
        path=original(sl,home,seed,octaves,graph,excluded)
        if not graph or len(path)!=len(base['structure']):raise ValueError('Different structural plan')
        grips,edges,initial=graph
        if any(g not in grips[i] for i,g in enumerate(wanted)):raise ValueError('Incompatible grip')
        path[:n+1]=wanted
        if initial[grips[0].index(path[0])]<=0:raise ValueError('Impossible entrance')
        for i in range(n+1):
            a,b=path[i:i+2]
            if (edges[i][grips[i].index(a),grips[i+1].index(b)]<=0
                or decisions.constraint(sl[i],sl[i+1],a,b,sl[i+2])>=35):
                raise ValueError('Forbidden counterpoint edge')
        return path
    def constrain(i,mass,grips,old,right):
        # The next two positions can be reconsidered just before commitment.
        # Intersect with the native mask. Never restore vetoed mass.
        keep=follow(i,mass,grips,old,right)
        if i>n:return keep
        for j in (i,i+1):
            if j>n:continue
            keep=keep and (old if j==i else right)==wanted[j]
            for k,g in enumerate(grips[j]):
                if g!=wanted[j]:
                    if j==i:mass[k,:]=0
                    else:mass[:,k]=0
        if mass.sum()<=0:raise ValueError('No legal continuation')
        return keep
    with patch.object(decisions,'grip_path',draw),patch.object(play,'perform',fixed), \
         patch.object(landing63,'constrain',constrain),intent_hold.policy(base):
        return native(*args,**kw)


def guarded(native):
    if getattr(native,'_bass_anchor',False):return native
    @wraps(native)
    def read(*args,**kw):
        base=native(*args,**kw)
        if (not handoff.enabled.get() or kw.get('passes',1)!=1 or kw.get('style')!='air'
                or kw.get('light') or kw.get('continuation') or kw.get('bass')):return base
        try:
            offer=opening(base)
            if offer:
                trial=request(native,args,kw,base,*offer)
                if check(base,trial,*offer):return trial
        except (ValueError,AssertionError,IndexError,KeyError,RuntimeError,voice15.Blocked):
            pass
        return base
    read._bass_anchor=True
    return read

"""Rank a single upper-key renewal inside an existing harpsichord grip.

Called under speaking.policy's lock. Nothing in the MIDI is edited. The
native solver must actually deliver the indicated movement of one finger.
"""
from functools import wraps
from math import gcd
from unittest.mock import patch
import handoff
import play
import speaking
import voice15
from r120 import open120


def placements(table,meter,start,width,first):
    """Compare two onset intervals of fixed combined length, in ticks."""
    n,d=meter
    bar=n*3840//d
    if start<0 or start+width>=bar or not 0<first<width:return
    base=f'2|{width}|{n}/{d}'
    phase=base+'|'+open120.phase(meter,start)
    row=table.get(phase)
    if not row or row['support'][1]<3 or row['support'][2]<2:return
    div=gcd(first,width)
    current=f'{first//div}:{(width-first)//div}'
    p=row['p']
    prior=table[base]['p']
    if current not in p:return
    for shape,count in row['counts'].items():
        if not count or shape in (current,'other'):continue
        a,b=map(int,shape.split(':'))
        if width%(a+b):continue
        offset=width*a//(a+b)
        if abs(offset-first)>480:continue
        odds=p[shape]/p[current]
        lift=odds*prior[current]/prior[shape]
        if odds>=3 and lift>=1.5:
            yield offset,dict(context=phase,old=current,new=shape,ratio=odds,phaseGain=lift)


def proposals(p,i,plan):
    if not plan:return
    env,kb=p.env,p.kb
    slot=env.sl[i]
    if (env.organ or slot.part or slot.text not in ('_','53','6','63') or
        env.score[slot.event]['multi'] or env.enter[i] or env.leave[i] or env.carry[i] or
        i in kb.cad.land or i in kb.cad.starts or p.log[-1].get('prior') or
        getattr(slot,'hemi',0) or not env.tag.get('time_signature')):return
    contacts,held,taps=plan
    meter=tuple(env.tag['time_signature'])
    bar=meter[0]*3840//meter[1]
    origin=round(slot.beat*960)
    def offers():
        for j in range(1,len(taps)-1):
            (left,a,_),(tick,m,gap),(right,b,_)=taps[j-1:j+2]
            if m in (a,b) or min(left-p.a,tick-left,right-tick)<kb.ticks(.2):continue
            if (j>1 and left-taps[j-2][0]<kb.ticks(.2) or
                j+2<len(taps) and taps[j+2][0]-right<kb.ticks(.2)):continue
            start=(origin+left-p.a)%bar
            if start%240 or (tick-left)%240 or (right-left)%240:continue
            for offset,credit in placements(open120.cells(),meter,start,right-left,tick-left):
                new=left+offset
                if min(new-left,right-new)<kb.ticks(.2):continue
                before=max([contacts[m][0]]+[t for t,x,_ in taps[:j] if x==m])
                after=min([contacts[m][1]]+[t-g for t,x,g in taps[j+1:] if x==m])
                if (kb.sec(new-before)<.485 or kb.sec(new-before-gap)<.22 or
                    kb.sec(after-new)<.22 or
                    any(x==m and kb.sec(t-new)<.485 for t,x,_ in taps[j+1:])):continue
                # The two anchors and the moved key must still be free in
                # the original grip. Keep an untouched sounding companion.
                if not any(x!=m and t<=new-gap and u>new and
                           all(not (s-g<new and s>new-gap) for s,y,g in taps if y==x)
                           for x,(t,u,_,_) in contacts.items()):continue
                yield (i,j,tick,new,m,gap,left,a,right,b),credit
    yield from offers()


def indices(plan):
    return {(r['tick'],r['pitch'],r['hand']):r for r in plan['fingering']['assignments']}


def relevant(base,move):
    _,_,tick,new,m,gap,left,a,right,b=move
    rows=indices(base)
    if not all((t,x,'R') in rows for t,x in ((left,a),(tick,m),(right,b))):return False
    if sorted((t,x) for t,x,h in rows if h=='R' and left<=t<=right)!=[(left,a),(tick,m),(right,b)]:
        return False
    return sum(r['end']==tick-gap and x==m and h=='R' and 'transfer' not in r
               for (_,x,h),r in rows.items())==1


def preserves(base,trial,move):
    _,_,tick,new,m,gap,*_=move
    if any(base[k]!=trial[k] for k in ('seed','bass','structure','registration')):return False
    if [t['mpb'] for t in base['trajectory']]!=[t['mpb'] for t in trial['trajectory']]:return False
    a,b=indices(base),indices(trial)
    if (len(a)!=len(base['fingering']['assignments']) or len(a)!=len(b) or
        len(b)!=len(trial['fingering']['assignments'])):return False
    key=(tick,m,'R')
    if key not in a or 'transfer' in a[key]:return False
    earlier=[k for k,r in a.items() if k[1:]==key[1:] and r['end']==tick-gap]
    if len(earlier)!=1 or 'transfer' in a[earlier[0]]:return False
    a[earlier[0]]=dict(a[earlier[0]],end=new-gap)
    a[new,m,'R']=dict(a.pop(key),tick=new)
    return a==b


def observed(base,trial,move,credit,status):
    """Optional test hook outside the serialized reading."""


def guarded(native):
    if getattr(native,'_placement',False):return native
    @wraps(native)
    def read(*args,**kw):
        if not handoff.enabled.get():return native(*args,**kw)
        ordinary=speaking.plan
        options={}
        def gather(p,i,events,amount):
            plan=ordinary(p,i,events,amount)
            if amount>0:
                options.update(proposals(p,i,plan))
            return plan
        with patch.object(speaking,'plan',gather):
            base=native(*args,**kw)
        choice=next(((m,v) for m,v in sorted(options.items()) if relevant(base,m)),None)
        if not choice:
            observed(base,None,None,None,'none')
            return base
        move,credit=choice
        def propose(p,i,events,amount):
            plan=ordinary(p,i,events,amount)
            if plan and i==move[0] and any(m==move for m,_ in proposals(p,i,plan)):
                contacts,held,taps=plan
                taps=list(taps)
                _,j,_,new,m,gap,*_=move
                taps[j]=(new,m,gap)
                return contacts,held,taps
            return plan
        clock=[int(e['mpb']) for e in base['trajectory']]
        perform=play.perform
        def matched(*a,**kwargs):
            if kwargs.get('clock33') is None:kwargs['clock33']=clock
            return perform(*a,**kwargs)
        with patch.object(speaking,'plan',propose),patch.object(play,'perform',matched):
            try:
                trial=native(*args,**kw)
            except (ValueError,AssertionError,IndexError,KeyError,RuntimeError,voice15.Blocked):
                observed(base,None,move,credit,'declined')
                return base
        ok=preserves(base,trial,move)
        observed(base,trial,move,credit,'issued' if ok else 'changed hand or clock')
        return trial if ok else base
    read._placement=True
    return read

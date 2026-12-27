"""Make room for a short neighboring figure under a spreading chord."""
from functools import lru_cache
from pathlib import Path
import json,math

@lru_cache(1)
def reference():
    x=json.loads(Path(__file__).with_name('bite92.json').read_bytes())
    return tuple(math.exp(g)*.001 for g in x['log_ms'])

def budget(first,second,skew,room,normal):
    """Extra seconds before the neighbor, then before the return.

    The means describe short returns. The amount of clearance is a
    listening choice. Preserve the asymmetry of the actual leading hand.
    """
    if room<=0 or not .022<skew<first:return None
    ref,back=normal
    space=first-skew
    force=min(1.,max(0.,2.-4.*space/ref))
    if not force:return None
    # In a close crossing let the supporting key finish its spread first.
    # Lean a little longer on the principal, with a lighter return.
    open_by=force*(skew+max(0.,math.sqrt(first*ref)-first))
    finish_by=force*.25*max(0.,back-second)
    fraction=min(1.,room/(open_by+finish_by))
    if open_by*fraction<.012:return None
    return open_by*fraction,finish_by*fraction

def place(p,i,events,branch):
    if (branch['bound'] or branch['handoff'] or len(branch['keys'])!=3
        or p.without_time or i in p.level or getattr(p,'clock',None)=='off'
        or p.kb.memory.feel=='straight'):return branch
    kb=p.kb
    m,n,last=branch['keys']
    if m!=last or abs(m-n)not in (1,2):return branch
    notes=branch['events']
    if len(notes)!=3 or any(r[3:5]!=('R','practice') for r in notes):return branch
    (a,u,*x),(b,v,*y),(c,w,*z)=notes
    if [a,b,c]!=list(branch['on']) or not a<u<b<v<c<w:return branch
    # A supporting chord attack in this figure. No following-strand,
    # bass, handoff, trill, or deliberately blocked onset enters here.
    support=[t for t,stop,key,h,kind,_ in events if h=='R' and kind in ('spread','place')
             and key not in (m,n) and a<t<b and stop>b]
    if not support:return branch
    onset=max(support)
    changes=budget(kb.sec(b-a),kb.sec(c-b),kb.sec(onset-a),
                   kb.sec(min(p.b,w)-c)-.115,reference())
    if changes is None:return branch
    early,late=changes
    f=kb.ticks(early);g=kb.ticks(early+late)
    if f<1 or g<f:return branch
    slot=p.env.sl[i]
    end=min(v+g,b+f+kb.ticks(.167))if n%12 not in slot.pcs else v+g
    if end-b-f<kb.ticks(.038)or min(w,p.b)-c-g<kb.ticks(.115):return branch
    # The only changed durations are on the selected hand. Contacts
    # pass through the normal keybed, release, tie and fingering checks.
    shifted=[(a,u+f,*x),(b+f,end,*y),(c+g,w,*z)]
    if m%12 in slot.must and u+f-a+w-c-g<.205*(p.b-p.a):return branch
    p.log[-1]['room92']=dict(support=onset,was=[a,b,c],now=[a,b+f,c+g],
                            oldOff=[u,v,w],newOff=[u+f,end,w])
    return dict(branch,events=shifted,on=[a,b+f,c+g])

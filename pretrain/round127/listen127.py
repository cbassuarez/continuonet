"""A late stroke is a proposal. Test any affected later metre choices before accepting it."""
from types import SimpleNamespace
import keyaudit
from r110 import prefix110 as core
from r126 import timing126
from r024 import ledger24

def confirm(q,need):
    sig=q.get('time_signature')
    dim=core.size(sig)
    if not dim:return
    change=q['round024']['strokes24']['change']
    cut=change['cut']
    period,w=dim
    votes=[vote for r in q['voicelines']for vote in r.get('speaking',{}).get('timing',())
           if vote['start']>=cut]
    if not votes:return
    import assess10
    notes,tempo,_=keyaudit.decode(assess10.encode(q))
    upper=[(a,b,m)for a,b,m,h in notes if h==2]
    rows=[dict(a=a,u=b,m=m,hand='R')for a,b,m in upper]
    bass=[dict(on=t,d=d,b=m)for m,t,d,_ in q['bass']]
    env=SimpleNamespace(score=bass,sl=[SimpleNamespace(beat=q['structure'][0]['beat'])])
    clock=keyaudit.clock(tempo)
    heard=[]
    for v in votes:
        x=v['start']
        live=core.pulse.hear(upper,x,w,.060*w*960000000/(clock(x+w)-clock(x)))[0]
        need(live==v['now'],'stroke changes a measured renewal')
        proxy=SimpleNamespace(a=x,env=env,tempo15=tempo,kb=SimpleNamespace(notes=rows))
        probs,length,old=core.forecast(proxy,sig,period,w)
        best=0.;wanted=-1
        for n,(z,seconds,jitter)in enumerate(v['options']):
            gain=timing126.prefer(probs,v['was'],z,seconds,jitter)
            if gain>best:best=gain;wanted=n
        need(v['selected']==wanted,'stroke contradicts a later pulse')
        mass=max(1.e-7,float(sum(probs[2:11])))
        scores=[round(float(probs[v[k]])/mass,6)for k in ('was','now')]
        if [v['before'],v['after']]!=scores:
            heard.append(dict(start=x,original=[v['before'],v['after']],heard=scores))
            v.update(before=scores[0],after=scores[1],history=length,carried=old)
    if heard:
        change['confirmed127']=heard
        q['round024']['evidence']=ledger24.evidence(q)

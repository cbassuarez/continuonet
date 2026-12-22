"""MR09. Controlled realization and an independent 4 x 4 ending exercise.

The bass, the sign choices, phrase lengths and inner parts are arranged for
this test. Rank playable divisions against the two models. Keep the early
contacts of MR08 B, including the last principal as the start of the gloss.
"""
import json,math,shutil,sys
from copy import deepcopy
from itertools import product
import numpy as np

from clausula_fit import OUT,context,predict
import passaggi
from closing_roles import options
from joined_study import shape,music
from close_example import (BASS,Q,notes,item,organize,record,rendered,store,save,r,assess10,
                           keyaudit,figcheck,sonority9)
from plates import fingers
from clausula_view import build

PREV=OUT.parent/'micro-08'
JOINT=json.loads((OUT/'model.json').read_text())
ROWS={x['id']:x for x in passaggi.trained()['corpus']}
STAGES={2:'5#3',3:'54-5#3',4:'64-54-5#3',5:'5#3-64-54-5#3'}


def rank(span,prior,d,final,mark,answer,*,continuation=False,max_moves=9,skip=(),triple=True):
    # Preserve the plain line's last interval (Ortiz, first manner).
    # Rank only paths still possible under that prior constraint.
    c=context(d,73,74,45,50,prior,True,triple,final,mark,answer)
    prob=dict(zip(JOINT['labels'],predict(JOINT['weights']['joint'],'joint',c).tolist()))
    candidates=[]
    for h in options("close",74,-1,span,register=(70,76),trill=mark):
        x=h['path']
        if len(x)-1>max_moves or h['id'] in skip:continue
        row=ROWS[h['id']]
        if bool(row['tail'])!=continuation:continue
        label='return' if x[-2]==-1 else 'step'
        if x[-2] not in (-1,1):continue
        if min(x)<-2 or x[0:2]==[-1,-1]:continue
        joint=h['score']+math.log(prob[label])
        candidates.append(dict(**h,label=label,joint=joint))
    # Match the requested C#-D voice even if a freer path is more likely.
    pool=[h for h in candidates if h['pitches'][-2]==73]
    best=max(pool,key=lambda h:h['joint'])
    return dict(choice=best,comparison=candidates,context=c,probability=prob)


def put(p,plan,from_q,to_q,ease=0.,tail=False):
    h=plan['choice'];row=ROWS[h['id']]
    w=row['values']
    # A measured broadening of equal short notes, when requested. Renormalize
    # within the approach. No delay of the destination, no fixed ratio in print.
    if ease:
        assert len(set(w))==1
        w=[v*(1+ease*(2*i/(len(w)-1)-1)) for i,v in enumerate(w)]
    times=[from_q+(to_q-from_q)*sum(w[:i])/sum(w) for i in range(len(w)+1)]
    keys=h['pitches']
    if tail:
        k=row['arrival']
        for i,n in enumerate(row['tail']):
            times.append(to_q+(to_q-from_q)*sum(row['weights'][k:k+i+1])/sum(w))
        keys=keys+[n['pitch'] for n in h['after']]
    else:assert not h['after']
    for j,(m,a,b) in enumerate(zip(keys[:-1],times,times[1:])):
        item(p,m,a,b if b==to_q else b-(.072 if b>to_q else .017))
    plan.update(realized=keys,times=times,ease=ease)
    return keys[-1],times[-1]


def cut(p,a,b):
    p['actions']=[n for n in p['actions'] if n['bass'] or not a<=n['on']<b]


def study(base):
    p=deepcopy(base)
    sec=record.clock(p)[1]
    def note(m,a,b):item(p,m,a,b)
    cut(p,6,12)
    # A light passing return, the A continues into the D bass. Avoid doubling
    # the rising E3-F3 in octaves in the next two chords.
    note(64,6,8.9375);note(69,6.045,9.89)
    first=rank(sec(9)-sec(6),69,3,False,True,False,max_moves=5)
    put(p,first,6,9)
    note(65,9,9.97);note(74,9,9.986)
    note(67,10,10.95);note(72,10,11.89)
    note(65,11,11.91);note(69,11.035,11.91)
    # The last strike of the prepared shake doubles as the first of the next
    # division. No cut or restart at the tonic. Preserve written timing across it.
    a=max(n['on'] for n in p['actions'] if n['m']==73 and n['on']<21)
    cut(p,a,24)
    inner=rank(sec(21)-sec(a),70,3,False,True,True,continuation=True)
    k,u=put(p,inner,a,21,tail=True)
    assert k==74 and u<23.55
    note(k,u,23.548);note(72,23.566,24)
    note(65,21,26.9)
    note(62,24.052,26.9)
    for n in p['actions']:
        if n['m']==64 and n['on']==18:n['end']=20.9375
        if n['m']==70 and 24<=n['on']<25:n['on']=24.
    organize(p)
    return p,dict(passing=first,inner=inner)


def ending(body,stages,penult,answer):
    p=deepcopy(body)
    sec=record.clock(p)[1]
    cut(p,33,39)
    def note(m,a,b):item(p,m,a,b)
    d=3/(stages-1);at=36-d
    p['expanded']=BASS.rsplit('A2:5#3*3',1)[0]+'A2:'+STAGES[stages]+'*3'+BASS.rsplit('A2:5#3*3',1)[1]
    note(69,33.045,38.75)
    if stages==5:note(64,33,33+d);note(73,33.011,33+d)
    if stages>=4:note(65,36-3*d,36-2*d)
    note(64,max(33,36-2*d),35.9375)
    if stages>=3:
        start=36-min(3,3*d)
        if stages==3:
            # Prepare the 4 before the dominant.
            cut(p,32,33)
            note(72,32,32.464);start=32.5
        note(74,start,at)
    entry=dict(stages=stages,penult=penult,answer=answer,at=at)
    if penult:
        plan=rank(sec(36)-sec(at),74 if stages>2 else 70,d,True,penult,answer,max_moves=4)
        put(p,plan,at,36,ease=.16 if len(set(ROWS[plan['choice']['id']]['values']))==1 else 0.)
        entry['division']=plan
    else:note(73,at,36)
    note(65,36,38.75)
    if answer:
        note(74,36,36.41);note(76,36.48,36.625);note(74,36.695,38.81)
    else:note(74,36,38.81)
    organize(p)
    return p,entry


def check(p,base,plans):
    data=assess10.encode(p)
    ns,tm,q=keyaudit.decode(data)
    assert sorted(map(tuple,ns))==notes(p) and q==Q
    assert record.clock(p)[0]==record.clock(base)[0]
    bass=lambda x:[n for n in notes(x) if not n[3]]
    assert bass(p)==bass(base)
    prefix=lambda x:[n for n in notes(x) if 18*q<=n[0]<18.89*q and n[2]>=73]
    assert prefix(p)==prefix(base)
    for line in [BASS,p['expanded']]:
        literal=figcheck.check(line,p['sig'],p['events'],.01)
        assert not literal['misses'] and literal['bass']['pitches_and_onsets_match'],literal['misses']
    effective=p['expanded'].replace('D3*3','D3:53*3')
    report=sonority9.analyze(data,dict(p,expanded=effective))
    assert not report['alerts'] and not report['summary']['weak'],report['alerts']
    fp=fingers(data)
    rh=[(a,b,m) for a,b,m,h in ns if h==2]
    sec=record.clock(p)[1]
    stats=[]
    for t in (9,21,36):
        at=t*q
        for m,v in [(64,65),(73,74)]:
            assert any(b==at-(60 if m==64 else 0) and k==m for a,b,k in rh)
            assert any(a==at and k==v for a,b,k in rh)
        assert any(a<at<b and m==69 for a,b,m in rh)
        def sides(keys):
            prev=max(a for a,b,m,h in keys if h and a<at)
            nxt=min((a for a,b,m,h in keys if h and a>at),default=None)
            ms=lambda a:round(abs(sec(a/q)-sec(t))*1000,2)
            return [ms(prev),ms(nxt) if nxt else None]
        stats.append(dict(q=t,seconds=.13+sec(t),old=sides(notes(base)),new=sides(notes(p))))
    for division in plans:
        for m,t in zip(division['realized'],division['times'],strict=True):
            assert any(a==round(t*q) and k==m for a,b,k in rh)
    return data,dict(joins=stats,summary=report['summary'],finger_count=len(fp['assignments']),figures=p['expanded'])


def timeline(p,seconds):
    sec=record.clock(p)[1]
    when=lambda t:round(.13+sec(t),5)
    names='C C♯ D E♭ E F F♯ G G♯ A B♭ B'.split()
    def note(a,b,m,voice):
        return dict(start=when(a/Q),end=when(b/Q),label=names[m%12]+str(m//12-1),voice=voice)
    cues=[]
    for label,left,end,d in [('In passing',3,12,9),('Inner close',12,27,21),('Final close',27,39,36)]:
        rh=[(a,b,m) for a,b,m,h in notes(p) if h]
        ns=[]
        for a,b,m in rh:
            if a>=end*Q or b<=left*Q:continue
            # Name only the two outside lines of the right hand. Use
            # the score entrances, allowing for the rolled middle notes.
            t=a/Q
            top=m>=70 or (m==69 and (5.4<t<6 or 14<=t<18 or 29<t<32)) or (m==67 and 17<=t<18)
            bottom=m<=65 or (m==67 and 10<=t<11)
            if top or bottom:ns.append(note(a,b,m,'upper' if top else 'lower'))
        cues.append(dict(label=label,start=when(left)-.1,end=when(end)-.1 if end<39 else seconds,arrival=when(d),notes=ns))
    save(OUT/'voices.json',dict(seconds=seconds,cues=cues))


def main():
    base=shape(music('minor','dominant'),'sustain')
    assert assess10.encode(base)==(PREV/'sustain.mid').read_bytes()
    body,plans=study(base)
    audit={}
    extracts={}
    for n,a,b in product(STAGES,[False,True],[False,True]):
        p,info=ending(body,n,a,b)
        k=f'{n}-{int(a)}{int(b)}'
        data,detail=check(p,base,list(plans.values())+([info['division']] if a else []))
        audit[k]=dict(plan=info,**detail)
        stage=OUT/'controls'
        stage.mkdir(exist_ok=True)
        (stage/(k+'.mid')).write_bytes(data)
        if '--controls' in sys.argv:
            sec=record.clock(p)[1]
            audio=rendered(p,data)[r.frames(sec(30)+.03):].copy()
            audio[:r.frames(.04)]*=np.linspace(0,1,r.frames(.04))[:,None]
            extracts[k]=audio
        if k=='5-10':chosen=p,data,detail,info
    if extracts:
        factor=10**(min(min(-19.8-l,-2.4-peak) for l,peak in (r.meter(x) for x in extracts.values()))/20)
        for k,x in extracts.items():
            args,buf=r.audio(x*factor)
            r.ff('-v','error','-y',*args,'-map_metadata','-1','-b:a','192k',str(stage/(k+'.mp3')),data=buf)
    p,data,detail,info=chosen
    print([h['choice']['id'] for h in [*plans.values(),info['division']]],detail['joins'],flush=True)
    save(OUT/'controls/audit.json',audit)
    save(OUT/'reading.json',dict(**plans,final=info,**detail))
    if '--render' not in sys.argv:return
    (OUT/'full.mid').write_bytes(data)
    x=rendered(p,data)
    l,peak=r.meter(x)
    info=store(OUT/'full',x*10**(min(-19.8-l,-2.4-peak)/20),True)
    print(info,flush=True)
    save(OUT/'audio.json',info)
    shutil.copyfile(PREV/'sustain.mp3',OUT/'earlier.mp3')
    timeline(p,info['seconds'])
    build(OUT)


if __name__=='__main__':main()

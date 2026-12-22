"""Adapt the contour of a keyboard strand to the actual free fingers.

Use a shortest path over possible scale pitches. Match intervals from the
sampled phrase and the live preceding pitch. Preserve one onset of the
structural voice. Do not re-key an already sounding common tone.
"""
from keybed import MS
import cadence9

def line_events(s,grip,kb,t,d,free,active,fixed,allowed_low,reserved,future,line,rng,enter=(),leave=(),carry=()):
    if len(line)<2:return None
    safe=getattr(s,'guarded',False)
    r=sorted(set(free)|(active-fixed),reverse=True)
    # A prescribed arrival controls the first attack, a resolution source
    # controls the last. Neither necessarily freezes a whole measure.
    top=getattr(kb.right,'lead21',None) or grip[-1]
    actual=getattr(kb.right,'support21',None) or grip
    if top in fixed and top not in carry and not (top in enter and top in leave):
        r=[top]+r
    if safe:
        r=[top] if top not in carry else []
    for home in r:
        start=kb.down(home,t)
        others=set(actual)-{home}
        low=max(allowed_low+1,max(others,default=home)-12,home-7,grip[1]+1 if home==grip[-1] else 0)
        high=min(84,min(others,default=home)+12,home+7)
        if getattr(kb.right,'lead21',None):
            low=max(low,max((z+1 for z in others if z<home),default=low))
            high=min(high,min((z-1 for z in others if z>home),default=high))
        # Once the voice is selected the rest of this beat belongs to its
        # neighbours. Suppress the diatonic counterpart of an altered third.
        pcs={(p+s.sig*7)%12 for p in (0,2,4,5,7,9,11)}
        for pc in s.pcs:
            if pc not in pcs:
                pcs.discard((pc-1)%12 if '#' in s.text else (pc+1)%12)
        pcs.update(s.pcs)
        if safe:pcs-=cadence9.excluded(s)
        keys=[m for m in range(low,high+1) if m%12 in pcs and m not in others
              and (m==home or (m not in reserved and not kb.down(m,t)))]
        if len(keys)<2:continue
        # Source attack and duration pairs are retained on the metrical grid.
        on=[];src=[];gate=[]
        for a,b,p in line:
            if on and kb.sec(a-on[-1])<.088:continue
            if kb.sec(d-a)<.088:continue
            on.append(a);src.append(p);gate.append(b)
        if getattr(kb.memory,'period26',False) and (len(on)!=len(line) or on and on[0]):
            continue
        if len(on)<2:continue
        if start or home in enter:on[0]=0
        if home in leave and start and not safe:continue
        anchor=0 if start or on[0]<kb.ticks(.04) else len(on)-1
        if home in leave:anchor=len(on)-1
        if home in enter:anchor=0
        if safe and hasattr(kb.right,'contour17'):
            strand=kb.right.contour17(s,grip,t,d,on,src,keys,anchor,start,enter,leave,future)
            if not strand:continue
        else:
            costs={};parents=[]
            for j,a in enumerate(on):
                layer={};back={}
                for m in keys:
                    if j==anchor and m!=home:continue
                    if safe and ((j==0 and (start or home in enter)) or (j==len(on)-1 and home in leave)) and m!=home:continue
                    if m in kb.keys and not (m==home and start):
                        old=kb.keys[m]
                        if kb.abs(t+a)<max(old['off']+50*MS,old['onset']+149*MS):continue
                    strong=int((a%960)<10)
                    chord=m%12 in s.pcs
                    if safe and not chord:
                        # A diminution must be short, weak and connected by step
                        # to a real chord tone. Do not substitute a second third.
                        if not j or j==len(on)-1 or strong:continue
                        if (m-s.b)%12 in (3,4) and (3 in s.degrees or 4 in s.degrees):continue
                        gap=kb.sec(on[j+1]-a)
                        if gap>.323 or (a<kb.ticks(.08)):continue
                        if gap>.2 and any((m-p)%12 in (1,11) for p in (*others,s.b)):continue
                    c=.085*abs(m-home)+(.55+.68*strong if not chord else 0.)
                    c+=.29*abs(m-home-(src[j]-src[anchor]))
                    if j==0:
                        former=getattr(kb.right,'frame21',None)
                        prev=former.line()[-1] if former and former.line() else kb.solo
                        layer[m]=c+(.22*abs(prev-m) if prev is not None else 0.)
                        continue
                    move=src[j]-src[j-1]
                    candidates=[]
                    for p,acc in costs.items():
                        delta=m-p
                        if not delta or abs(delta)>9:continue
                        if safe and (not chord or p%12 not in s.pcs):
                            if abs(delta)>2 or (not chord and p%12 not in s.pcs):continue
                        # Respect contour even if transposition changes step size.
                        err=.72*abs(delta-move)+1.15*(move*delta<0)
                        if p%12 not in s.pcs and abs(delta)>2:err+=1.35
                        candidates.append((acc+err+c,p))
                    if candidates:layer[m],back[m]=min(candidates)
                costs=layer;parents.append(back)
            if not costs:continue
            m=min(costs,key=lambda p:costs[p]+.22*abs(future-p)+.95*(p%12 not in s.pcs))
            strand=[m]
            for parent in parents[:0:-1]:strand.append(parent[strand[-1]])
            strand.reverse()
            if safe and len(strand)>5 and len(set(strand))==2:continue
        on,gate=kb.memory.place(t,d,kb,on,gate,strand,start)
        if hasattr(kb.right,'strand13'):
            on,gate=kb.right.strand13(s,t,on,gate,strand,start)
        notes=[];extension=None
        for j,(m,a) in enumerate(zip(strand,on)):
            stop=on[j+1] if j+1<len(on) else d
            u=min(stop,max(a+kb.ticks(.055),gate[j]))
            u=max(a+kb.ticks(.04),u-kb.ticks(rng.uniform(.005,.029)))
            if j+1==len(on):
                if m==home and (m not in reserved or home in leave):u=d
                elif m in reserved:u=min(u,d-kb.ticks(.056))
                if m%12 not in s.pcs and kb.sec(d-u)>.18:u=d-kb.ticks(.064)
            if safe and m%12 not in s.pcs:u=min(u,a+kb.ticks(.182))
            if safe and j==len(on)-1 and home in leave and m==home:u=d
            if not j and start:extension=t+u
            else:notes.append((t+a,t+u,m,'R','strand',m==home))
        if notes:return home,extension,notes
    return None

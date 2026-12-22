"""Identify an approach, arrival and continuation before choosing grips.
The written accidentals take priority. All decisions stay in the trace."""
from figures import stack,interval,decode
from dataclasses import replace
import math

def classify(sl,i,home,period,wrap):
    a,b=sl[i-1],sl[i]
    tonic=b.b%12==home
    dominant=(b.b-home)%12==7
    root=b.role in ('_','53')
    motion=(b.b-a.b)%12
    if not root:return ''
    if a.role in ('53','_','7') and motion==5:
        if tonic:return 'authentic'
        if (b.b-1)%12==a.degrees.get(3) and (a.role=='7' or i==len(sl)-1):return 'local'
    if dominant and motion==11 and a.role=='6':return 'phrygian'
    if (a.b-home)%12==7 and (b.b-home)%12 in (8,9) and a.role in ('53','7','_'):
        if a.degrees.get(3)==(home-1)%12 or 3 not in dict(stack(a.text)):return 'evaded'
    if tonic and motion==7 and a.role in ('53','_') and (wrap or i==len(sl)-1):return 'plagal'
    if dominant and (i==len(sl)-1 or wrap or b.d>=period):
        if i+1<len(sl) and (sl[i+1].b-home)%12 in (0,8,9):return ''
        return 'half'
    return ''

def alter(s,major):
    if 3 in dict(stack(s.text)) or s.role not in ('_','53','7'):return s
    pc=(s.b+(4 if major else 3))%12
    if pc==s.degrees.get(3):return s
    mark=next((m for m in ('n','#','b') if interval(s.bass,3,m,s.sig)==pc),None)
    if mark is None:return s
    symbol=('7' if s.role=='7' else '5')+mark+'3'
    role,pcs,must,deg=decode(s.bass,symbol,s.sig)
    return replace(s,role=role,pcs=pcs,must=must,degrees=deg,text=symbol)

def plan(sl,score,src,meter,style):
    if style not in ('key','italian','open'):raise ValueError('Closing third must be key, italian or open')
    home=src['tonic'];events=[];hemis=[];edits=[]
    def set_third(i,where):
        s=sl[i];new=alter(s,True)
        if new!=s:
            edits.append(dict(slot=i,written=s.text,effective=new.text,reason=where))
            sl[i]=new;score[s.event]['parts'][s.part]['tones']=list(new.pcs)
    # Only infer an unwritten leading tone in a local dominant function.
    for i in range(1,len(sl)):
        wrap=sl[i-1].cycle!=sl[i].cycle
        kind=classify(sl,i,home,meter,wrap)
        if not kind:continue
        a,b=sl[i-1],sl[i]
        terminal=i==len(sl)-1
        level='terminal' if terminal else 'turnaround' if wrap else 'internal'
        if kind in ('authentic','evaded'):set_third(i-1,'dominant')
        if kind in ('phrygian','half') and (terminal or kind=='phrygian'):set_third(i,'dominant arrival')
        if terminal and kind in ('authentic','plagal','local') and style=='italian':
            set_third(i,'early Italian final')
        events.append(dict(arrival=i,approach=i-1,beat=b.t,kind=kind,level=level))
    if len(sl)>1 and sl[-1].b%12==home and sl[-1].role in ('_','53') and style=='open':
        s=sl[-1]
        if sl[-2].role=='7' and (s.b-sl[-2].b)%12==5:
            edits.append(dict(slot=len(sl)-1,written=s.text,effective='keep third',reason='seventh resolves into third'))
        elif 4 in sl[-2].degrees and (s.b-sl[-2].b)%12==0:
            edits.append(dict(slot=len(sl)-1,written=s.text,effective='keep third',reason='fourth resolves into third'))
        elif 3 not in dict(stack(s.text)) and (s.b+7)%12 in s.pcs:
            s.open_fifth=True
            edits.append(dict(slot=len(sl)-1,written=s.text,effective='open fifth',reason='open ending'))
    for e in events:
        i=e['arrival'];a,b=sl[i-1],sl[i]
        b.arrival=e['kind'];a.approach=e['kind']
        a.to_end=e['level']=='terminal'
        if e['kind'] in ('authentic','local','evaded') and a.degrees.get(3)==(home-1 if e['kind']=='evaded' else b.b-1)%12:
            a.leading=a.degrees[3]
        if e['kind']=='phrygian':
            a.phrygian=b.b%12
        e['third']=None if getattr(b,'open_fifth',False) else (b.degrees[3]-b.b)%12
        # Only read a 3x2 group when the changes of bass or figures actually
        # articulate it. A regular 3+3 bass with two sustained chords is ambiguous.
        if meter not in (1.5,3,6) or b.t<2*meter or e['kind'] not in ('authentic','local','half','phrygian'):continue
        start=b.t-2*meter
        window=[s for s in sl[max(0,i-24):i] if start-1e-6<=s.t<b.t]
        pos={round((s.t-start)*3/meter,5):s for s in window}
        if not all(k in pos for k in (0,2,4)) or 3 in pos:continue
        if any(pos[k].d<meter/3 for k in (0,2,4)):continue
        for s in window:
            phase=(s.t-start)*3/meter
            s.hemi=int(round(phase/2))+1 if abs(phase%2)<1e-6 else -1
            if not s.part:score[s.event]['accent']=int(s.hemi>0)
        hemis.append(dict(start=start,arrival=b.t,pulse=2*meter/3,group=[0,2,4]))
    for s in sl:s.guarded=True
    sl[-1].terminal=True
    return dict(cadences=events,hemiolas=hemis,thirds=edits,style=style)

def motions(a,b,u,v):
    out=[]
    for j,(m,n) in enumerate(zip(u,v)):
        if m%12==getattr(a,'leading',None) and n-m==1:out.append(('cantizans',j,m,n))
        if getattr(a,'approach',None) in ('authentic','local') and m-n==2 and n%12==b.b%12:
            out.append(('tenorizans',j,m,n))
        if getattr(a,'phrygian',None)==n%12 and n-m==2:out.append(('upper_step',j,m,n))
    return out

def cost(a,b,u,v):
    c=0.
    if hasattr(a,'leading'):
        roles=motions(a,b,u,v)
        if not any(r[0]=='cantizans' for r in roles):c+=11 if a.to_end else 5.5
        if a.to_end and not any(r[0]=='tenorizans' for r in roles):c+=1.
        if sum(m%12==a.leading for m in u)>1:c+=12
    if hasattr(a,'phrygian') and not motions(a,b,u,v):c+=4.
    if getattr(b,'terminal',False):
        if getattr(b,'arrival',None) in ('authentic','local','plagal') and v[-1]%12!=b.b%12:c+=1.9
        if v[-1]-u[-1]>4 or u[-1]-v[-1]>4:c+=2.
    return c

def describe(env):
    data=env.cadences
    for e in data['cadences']:
        i=e['arrival']
        e['motions']=motions(env.sl[i-1],env.sl[i],env.path[i-1],env.path[i])
    return data

def excluded(s):
    third={3,4}
    degree={'6':6,'65':6,'64':4,'43':4,'42':2}.get(s.role,1)
    root=s.degrees.get(degree,s.b%12)
    harmony={*s.pcs,s.b%12}
    qualities={(m-root)%12 for m in harmony}&third
    banned={(root+q)%12 for q in third-qualities} if qualities else set()
    if 4 in s.degrees and degree==1:banned.update({(root+q)%12 for q in third})
    # A raised or lowered degree rules out its other inflection throughout.
    for n,mark in stack(s.text):
        if mark:
            banned.update(interval(s.bass,n,a,s.sig) for a in ('#','n','b'))
    return banned-harmony

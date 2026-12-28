"""Three consecutive attack groups with one movable interior position.

All score-time arguments are integer sixteenths relative to the written bar.
No performance observation or later action enters these features.
"""
from functools import lru_cache
import math

STYLES=('allemande','sarabande','prelude','air','sicili','gavot','gigue','courante')
BASIC=('even','long_short','short_long','long_pair','short_pair','near_middle','late',
       'first_eighth','last_eighth','first_quarter','last_quarter')
BEAT=('on_pulse','half','third','quarter_grid','eighth_grid')
PHASE=('begin_even','begin_long','end_short','begin_off_long','end_off_short',
       'compound_even','compound_two','compound_one','compound_long','compound_short',
       'full_pulse','half_to_pulse','late_to_pulse','late_to_half','strong_to_long',
       'compound_third','compound_two_thirds','first_pulse','last_pulse')
STYLE=tuple(s+'_'+k for s in STYLES for k in ('even','late','pulse'))
NAMES=BASIC+BEAT+PHASE+STYLE
DEPTHS={'width':len(BASIC),'beat':len(BASIC+BEAT),'phase':len(BASIC+BEAT+PHASE),'style':len(NAMES)}


def family(title):
    return next((s for s in STYLES if s in title.lower()),'other')


def grouping(meter):
    top,bottom=map(int,meter.split('/'))
    if top<=0 or bottom not in (2,4,8,16):
        raise ValueError(meter)
    compound=top>=6 and not top%3
    return 16*top//bottom, (48 if compound else 16)//bottom, compound


def support_key(meter,start,width):
    _,unit,_=grouping(meter)
    return f'{meter}:{width}:{start%unit}'


@lru_cache(maxsize=8192)
def design(meter,start,width,style):
    bar,u,compound=grouping(meter)
    if not 3<=width<=12 or start<0 or start+width>=bar:
        raise ValueError((meter,start,width))
    a=start%u
    b=(start+width)%u
    rows=[]
    for i in range(1,width):
        j=width-i
        m=(start+i)%u
        eq=i==j
        ls=i==3*j
        sl=j==3*i
        on=m==0
        late=(i-j)/width
        xs=[eq,ls,sl,i==2*j,j==2*i,1-abs(late),late,i==2,j==2,i==4,j==4,
            on,2*m==u,3*m in (u,2*u),not (start+i)%4,not (start+i)%2,
            not a and eq,not a and ls,not b and sl,bool(a) and ls,bool(b) and sl,
            compound and eq,compound and i==2*j,compound and j==2*i,compound and ls,
            compound and sl,width==u and eq,2*a==u and on,2*a>u and on,2*a>u and 2*m==u,
            not start and ls,compound and 3*m==u,compound and 3*m==2*u,i==u,j==u]
        for s in STYLES:
            xs.extend((eq,late,on) if s==style else (0,0,0))
        assert len(xs)==len(NAMES)
        rows.append(tuple(xs))
    return tuple(rows)


def probabilities(weights,meter,start,width,style='other'):
    logits=[sum(w*v for w,v in zip(weights,row)) for row in design(meter,start,width,style)]
    peak=max(logits)
    terms=[math.exp(v-peak) for v in logits]
    return [x/sum(terms) for x in terms]

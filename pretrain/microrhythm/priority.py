"""MR05. Rank possible sites within a voice. Scores are contrasts, never an obligation.

The optional rules below apply to particular gestures and repertoires only.
All lookahead describes the undecorated score or already planned voice leading.
"""
import json
import re
from pathlib import Path


def load(path=None):
    weights=json.loads(Path(path or Path(__file__).with_name('positions.json')).read_text())
    if weights['version']!='MR05':raise ValueError('Expected MR05 positions')
    return weights


def dance(name):
    n=name.casefold()
    for tag,parts in [('sarabande',('sarabande',)),('allemande',('allemande',)),
                      ('gavotte',('gavote','gavotte')),('courante',('courante',)),
                      ('gigue',('gigue',)),('prelude',('prelude',)),('air',('_air','air_')),
                      ('chaconne',('chaconne',)),('sicilienne',('siciliene','sicilienne'))]:
        if n==tag or any(s in n for s in parts):return tag
    return 'unspecified'


def position(signature,beat):
    n,d=map(int,signature.split('/'))
    compound=n>=6 and n%3==0
    bar=n*4/d
    unit=(3 if compound else 1)*4/d
    pulses=n//3 if compound else n
    x=round((beat%bar)/unit,6)%pulses
    j=int(x)
    part=round(x-j,5)
    place=('downbeat' if x==0 else 'second' if x==1 else 'third' if x==2 else
           'fourth' if x==3 else 'beat' if part==0 else
           'middle subdivision' if part==.5 or compound and abs(part-1/3)<.001 else
           'last subdivision' if compound and abs(part-2/3)<.001 else 'other subdivision')
    return dict(place=place,signature=signature,unit=unit,pulses=pulses,compound=compound,
                pulse=j,phase=part,onbeat=not part,down=x==0,last=x==pulses-1)


def interval(a,b):
    return (a-b)%12 if a is not None and b is not None else None


def describe(*,host,bass,duration,signature,beat,style='unspecified',before=None,after=None,
             prev_bass=None,next_bass=None,fig=(),attack=True,preparation=False,
             resolving=False,opening=False,close=False,arrival=False,ending=False,
             bass_motion=False,bridge=False):
    pos=position(signature,beat)
    inc=None if before is None else host-before
    out=None if after is None else after-host
    pc=interval(host,bass)
    dest=interval(after,next_bass)
    approaching=interval(next_bass,bass)==5
    if approaching and dest==0 and out==1 and pc==4:
        role='cantizans'
    elif approaching and dest==0 and out in (-1,-2) and pc==7:
        role='tenorizans'
    elif approaching and pc in (10,11) and dest in (3,4) and out in (-1,-2):
        role='seventh to third'
    elif approaching:
        role='other voice over falling fifth'
    elif out==1 and dest==0 and interval(next_bass,bass) in (1,2):
        role='stepwise close candidate'
    else:
        role='other'
    figures=sorted({int(k) for entry in fig for k in re.findall('[2-9]',str(entry))})
    return dict(pos,host=host,bass=bass,before=before,after=after,duration=duration,
                style=dance(style),inc=inc,out=out,pc=pc,dest=dest,approaching=approaching,
                arriving=interval(bass,prev_bass)==5,role=role,fig=figures,
                attack=attack,preparation=preparation,resolving=resolving,
                opening=opening,close=close,arrival=arrival,ending=ending,
                bass_motion=bass_motion,bridge=bridge)


def factors(x):
    """No labels, source identifiers, future execution or performer. Units are quarter notes."""
    meter={'bar start':x['down'],'on pulse':x['onbeat'],'last pulse':x['last'],
           'middle of four':x['pulses']==4 and x['pulse']==2 and x['onbeat'],
           'second of three':x['pulses']==3 and x['pulse']==1 and x['onbeat'],
           'part of beat '+x['place']:True,
           'meter '+x['signature']+' '+x['place']:True}
    if x['style']!='unspecified':
        meter[x['style']+' '+x['place']]=True
        meter[x['style']+' on pulse']=x['onbeat']
    if x['duration']>=x['unit']:
        meter['long beat start']=x['onbeat']
        meter['long downbeat']=x['down']
    pc=x['pc']
    fig={'bass moving':x['bass_motion'],'unknown bass':pc is None,
         'approaching by fifth':x['approaching'],'arrived by fifth':x['arriving'],
         'marked figure':bool(x['fig']),'opening':x['opening'],'end of span':x['ending'],
         'next closes span':x['close'],'arrived at rest':x['arrival'],
         'interval '+str(pc):True}
    for k in (3,4,5,6,7,9):
        if k in x['fig']:fig['figure '+str(k)]=True
    a,b=x['inc'],x['out']
    def motion(d):
        if d is None:return 'gap'
        return {0:'repeat',1:'up semitone',2:'up tone',-1:'down semitone',
                -2:'down tone'}.get(d,'leap up' if d>0 else 'leap down')
    line={'into '+motion(a):True,'out '+motion(b):True,
          'shape '+motion(a)+' to '+motion(b):True,
          'turning':(a or 0)*(b or 0)<0,'same direction':(a or 0)*(b or 0)>0,
          'step descent at beat':b in (-1,-2) and x['onbeat'],
          'step ascent at beat':b in (1,2) and x['onbeat'],
          'prepares suspension':x['preparation'],'release of suspension':x['resolving'],
          'holds over bass':x['bridge'],'function '+x['role']:True,
          'approach to rest by step':x['close'] and b in (-2,-1,1,2),
          'closing voice':x['role'] in ('tenorizans','cantizans'),
          'dominant arrival':x['arriving'] and pc==0}
    return {k:[n for n,val in z.items() if val] for k,z in
            [('meter',meter),('figure',fig),('line',line)]}


def score(weights,site):
    groups=factors(site)
    contributions={k:sum(weights[k].get(n,0.) for n in names) for k,names in groups.items()}
    return dict(contributions,total=sum(contributions.values()),eligible=site['attack'])


def advice(x,practice,kind,*,solo=False,alone=False,solo_cadenza=False):
    """Source-specific editorial ordering. A held contact never becomes a new onset."""
    if solo_cadenza:
        return 'wait','leave the soloist the 6/4'
    if not x['attack']:
        if practice=='bach' and kind=='delayed turn' and x['preparation']:
            return 'inside','keep the suspension sounding first'
        return 'hold','the key is already down'
    if practice=='bach' and kind=='long appoggiatura':
        if x['pulses']==3 and not x['down']:
            return 'lower','variable grace away from the triple downbeat'
        if x['duration']>=x['unit'] and x['onbeat']:
            return 'higher','long note on an eligible pulse'
    if practice=='diruta' and kind=='tremolo' and (alone or x['opening']):
        return 'higher','exposed hand or imitative opening'
    if practice=='tartini' and solo and kind=='trill' and x['opening']:
        return 'lower','opening of the solo air'
    return 'open','no specific instruction applied'

"""Conditional distributions of notation. No physical timings or play rules."""
from math import isfinite

TASKS={'mark':('plain','marked'),'family':('trill','mordent','turn','grace','other'),
       'grace_into':('down','up','repeat','leap'),'move':('direct','active'),
       'shape':('wide','alternation','reversal','run','mixed'),
       'begin':('mid_or_later','early'),'join':('down','up','repeat','leap')}


def motion(d):
    if d is None:
        return 'x'
    if d==0:
        return '='
    if abs(d)<=2:
        return 'u' if d>0 else 'd'
    return 'U' if d>0 else 'D'


def buckets(bar,pulse,beat,length,prev_length,prev,goal,top):
    """bar, pulse, beat, host and previous duration in written quarters. Pitches as directed intervals."""
    if (not all(isfinite(a) and a>0 for a in (bar,pulse,length)) or not 0<=beat<bar
            or prev_length is not None and (not isfinite(prev_length) or prev_length<=0)
            or (prev_length is None)!=(prev is None) or top not in (0,1)
            or not all(x is None or isfinite(x) for x in (prev,goal))):
        raise ValueError('Invalid written context')
    phase='b' if beat==0 else 'p' if abs(beat/pulse-round(beat/pulse))<1e-6 else 'w'
    amount='s' if length<pulse/2 else 'h' if length<pulse else 'e' if length==pulse else 'l'
    meter='3' if abs(bar/pulse-3)<1e-6 else 'm'
    width='e' if pulse<1 else 'q' if pulse==1 else 'd' if pulse==1.5 else 'l'
    clock=phase+amount+meter+width
    prior='x' if prev_length is None else 's' if prev_length<length else 'e' if prev_length==length else 'l'
    place='t' if top else 'i'
    previous=phase+amount+prior+motion(prev)+place
    next_note=phase+amount+motion(goal)+place
    both=previous+motion(goal)
    return clock,previous,next_note,both


def probabilities(head,tags,mode='full'):
    """Set the planned landing to unavailable with mode='past'. Clock and pooled are ablations."""
    if mode not in ('full','past','clock','pooled'):
        raise ValueError('Unknown comparison')
    def blend(index,key,prior,strength):
        counted=head[index].get(key)
        if not counted:
            return prior
        total=sum(counted)+strength
        return [(n+strength*p)/total for n,p in zip(counted,prior,strict=True)]
    counts=head[0]['all']
    p=[(n+1)/(sum(counts)+len(counts)) for n in counts]
    if mode=='pooled':
        return p
    clock=blend(1,tags[0],p,24)
    if mode=='clock':
        return clock
    previous=blend(2,tags[1],clock,48)
    if mode=='past':
        return previous
    goal=blend(3,tags[2],clock,48)
    both=[(a+b)/2 for a,b in zip(previous,goal,strict=True)]
    return blend(4,tags[3],both,64)


def predict(weights,task,*,bar,pulse,beat,prev_length,prev,goal,top,length=None,mode='full'):
    """Only a written host length for a sign. A path always spans one whole known pulse."""
    if task in ('move','shape','begin','join'):
        if length is not None:
            raise ValueError('The first subdivided duration would reveal the outcome')
        length=pulse
    if task not in TASKS or length is None:
        raise ValueError('Select a task and supply its written context')
    tags=buckets(bar,pulse,beat,length,prev_length,prev,goal,top)
    return dict(zip(TASKS[task],probabilities(weights[task],tags,mode),strict=True))

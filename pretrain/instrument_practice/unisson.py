"""Rousseau, Traité de la viole (1687), pp. 102–103. A final doubled unison."""
import json
from functools import lru_cache
from pathlib import Path
from hands import shapes
from viol_gesture import play

EPS=1e-9


@lru_cache(None)
def levels():
    return json.loads(Path(__file__).with_name('unisson_levels.json').read_text())['pairs']


def free_time(previous):
    """Unoccupied time before release, never any of the off-string interval."""
    if (len(previous['shape'])!=1 or previous['shape'][0][1] or
            previous.get('division') or previous.get('slur')):
        return 0.
    last=previous['strokes'][-1]
    return max(0.,min(last['off'],previous['until'])-last['on'])


def pairing(key,layer,bank):
    # Only exact recordings on both courses at one common dynamic.
    # One quieter layer is possible if the requested recording is absent.
    for chosen in (layer,layer-1):
        source=bank.get((key,chosen))
        measured=levels().get(f'{key}/{chosen}')
        if source and measured and source['hashes']==measured['hashes']:
            return chosen,source
    return None


def offer(*,s,penult,tonic,previous,source,bank,prior,start,span,connected,grip,ordinary,
          previous_notes=None):
    """Return a new physical proposal or None. Never alter the incoming hand."""
    if (len(grip)!=1 or grip[0][1] or s.text!='_' or s.b%12!=tonic or
            s.d<2 or span+EPS<1 or s.part or ordinary['slur'] or
            penult.b%12!=(tonic+7)%12 or penult.degrees.get(3)!=(tonic-1)%12 or
            previous['written']!=penult.b or previous['pitches'][0]!=penult.b):
        return
    # The proposed dominant must actually sound its leading third during
    # the last subdivision. A suspension alone cannot establish the arrival.
    if previous_notes is None:
        # On a double stop the stopped bass can fall silent before
        # the other string. A common bow end is insufficient evidence.
        if previous.get('division') or len(previous['shape'])!=1:
            return
        previous_notes=[(penult.b,x['on'],x['off'],0) for x in previous['strokes']]
    if not any(p%12==(tonic-1)%12 and m==penult.b and
               min(b,off,start,previous['until'])-max(a,on,previous['at'])>=.030-EPS
               for p,a,b,_ in source for m,on,off,_ in previous_notes):
        return
    both=next((pair for pair in shapes('viol',s.b,(s.b,)) if pair[1]==grip[0]),None)
    if not both or not bank:
        return
    # The hand may slide while the previous open string rings. The press
    # and the angular change of the bow are still paid at the boundary.
    free=free_time(previous)
    try:
        notes,info,after=play(both,start,span,prior,connected=connected,strong=s.beat==0,
                              prepare_s=free)
    except ValueError:
        return
    if (info['delay_s']>min(.040,ordinary['delay_s']+.012)+EPS or
            len(info['strokes'])!=len(ordinary['strokes'])):
        return
    choices=[]
    for j,(original,stroke) in enumerate(zip(ordinary['strokes'],info['strokes'])):
        if stroke['direction']!=original['direction']:
            return
        selected=pairing(s.b,original['dynamic'],bank)
        if not selected:
            return
        layer,recordings=selected
        stopped,opened=notes[2*j:2*j+2]
        if min(stopped[2],opened[2])-stroke['on']+EPS<.200:
            return
        # Share the original accent over one bow. The course tags carry
        # the exact sample layer through the ordinary saved-take codec.
        stroke['dynamic']=layer
        for contact in (stopped,opened):
            contact[3]=(contact[3]&~48)|(layer<<4)
        choices.append(dict(layer=layer,original=original['dynamic'],files=recordings['files'],
                            explicitOpen=recordings['explicit']))
    info['unisson']=dict(available=free,originalDelay=ordinary['delay_s'],strokes=choices)
    return both,notes,info,after

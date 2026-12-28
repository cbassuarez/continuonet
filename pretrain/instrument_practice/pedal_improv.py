"""R115 practice only. A harmonic proposal inside a still bass, before voicing."""
from contextvars import ContextVar
from contextlib import nullcontext
from fractions import Fraction
from functools import lru_cache
from itertools import groupby
import json
from pathlib import Path
from random import Random
from unittest.mock import patch

import figcheck
import figures
import pedal
import reader
import voice15
from opportunity import pulse
from r106 import form106

KEYBOARD=ContextVar('practice_keyboard',default=True)


def realize(config,project,keyboard):
    token=KEYBOARD.set(json.loads(config).get('instrument')!='viol')
    try:
        return project(config,keyboard)
    finally:
        KEYBOARD.reset(token)


@lru_cache(None)
def weights():
    return json.loads(Path(__file__).with_name('pedal_prior.json').read_text())['rows']


def spans(score,c):
    for _,group in groupby(score['slots'],lambda s:s.b):
        slots=list(group)
        # Never replace composed changes, accidentals or an enharmonic turn.
        if any(s.part or s.bass!=slots[0].bass or s.text!=slots[0].text for s in slots):
            continue
        s=slots[0]
        if s.text not in ('_','53','6','63') or s.b>55:
            continue
        # The cadence reader can raise the unwritten third on arrival, or
        # omit it in an open ending. Leave that whole event to the reader,
        # including when this statement is previewed before a continuation.
        if (s.text=='_' and slots[-1].event+1==len(score['events'])
                and s.b%12==score['tonic'] and (c.get('closing')=='open'
                or (c.get('closing')=='italian' and s.event and len(slots)==1))):
            slots=slots[:-1]
            if not slots:
                continue
        duration=sum(x.d for x in slots)
        if duration<8 or duration*60/c['bpm']<6 or len(slots)>48:
            continue
        if any(x.d*60/c['bpm']<.68 for x in slots):
            continue
        delta=(s.b-score['tonic'])%12
        end=slots[-1].event+1
        dominant=delta==7 and end<len(score['events']) and score['events'][end][0]%12==score['tonic']
        if delta and not dominant:
            continue
        # A minor dominant could require a raised leading tone. No invented
        # accidental or change of mode in this proposal.
        if dominant and (s.degrees[3]-s.b)%12!=4:
            continue
        yield slots,dominant


def grid(slots,c,meter):
    # Keep the written bass attacks intact. A whole event may be left open
    # to the reader's free divisions. Each inserted part divides it evenly.
    # 3/4 and 6/8 both span three quarters. Permit the three quarter
    # pulses in one and the two dotted pulses in the other. In common
    # time reserve two quarters per structural change.
    beat=pulse(c.get('meter',4))
    step=2 if meter==4 and beat==1 else beat
    unit=meter if step*60/c['bpm']<.82 else step
    counts=[]
    for i,s in enumerate(slots):
        n=max(1,min(16,round(s.d/unit)))
        if s.text in ('53','63') and n==1 and s.d==2*beat and s.d*60/c['bpm']>=1.8:
            n=2
        if len(slots)>=4 and i in (0,len(slots)-1) and s.d<=meter:
            n=1
        if abs(s.d/n*960-round(s.d/n*960))>.001:
            n=1
        counts.append(n)
    return counts


def route(slots,dominant,counts,rng,prior):
    """Sample conditional paths that have enough room to resolve."""
    sixth=slots[0].text in ('6','63')
    home='6' if sixth else '53'
    n=sum(counts)
    if n<4 or n>96:
        return []
    # Admissible movements are editorial. Rank destinations from evidence,
    # without importing a particular exercise or assuming a fixed continuo.
    edges={'53':('64','6','4','9','7'),'64':('4','53','6'),
           '4':('53',),'6':('53','64'),'9':('53',),'7':('6',)}
    if sixth:
        edges={'6':('64',),'64':('6',)}
    # A recurring explicit 5/3 or 6/3 must be present in every bass event.
    anchors=set()
    cursor=0
    for k in counts:
        if slots[0].text in ('53','63'):
            anchors.add(cursor)
        cursor+=k
    anchors.add(n-1)
    if dominant and not sixth and n>=5 and slots[0].text=='_':
        # Reserve the approach, 6/4 and the fourth before the major third.
        close={n-3:'64',n-2:'4'}
    else:
        close={}
    @lru_cache(None)
    def possible(i,a):
        if i==n:
            return a==home
        return any(possible(i+1,b) for b in allowed(i,a))
    def allowed(i,a):
        if i in anchors:
            return (home,) if a==home or home in edges[a] else ()
        if i in close:
            b=close[i]
            return (b,) if b==a or b in edges[a] else ()
        return (*edges[a],a) if a==home or a=='64' else edges[a]
    seq=[home]
    for i in range(1,n):
        a=seq[-1]
        bs=[b for b in allowed(i,a) if possible(i+1,b)]
        if not bs:
            return []
        def mass(b):
            if a==b:
                return .09 if len(seq)<2 or seq[-2]!=a else .003
            # In a longer span favour a different answer to a returning grip.
            seen=sum(x==a and y==b for x,y in zip(seq,seq[1:]))
            return prior[a][b]*(.18**seen)
        seq.append(rng.choices(bs,[mass(b) for b in bs])[0])
    if all(x==home for x in seq):
        return []
    return seq


def propose(c,prior=None):
    if (not KEYBOARD.get() or c.get('instrument') not in ('harpsichord','organ')
            or c.get('bpm',0)<=0 or c.get('bass') or c.get('upper') or c.get('stroke')
            or c.get('pince') or c.get('rh_options')):
        return None
    sig=str(c.get('meter',4))
    meter=4*float(Fraction(sig)) if '/' in sig else float(sig)
    src=figures.read(c['text'],c['key'],meter)
    if src['inferred']:
        return None
    rng=Random('pedal:'+str(c['seed']))
    words=src['text'].replace('|',' | ').split()
    places=[i for i,w in enumerate(words) if w!='|']
    changed={}
    for slots,dominant in spans(src,c):
        counts=grid(slots,c,meter)
        route_slots=route(slots,dominant,counts,rng,weights() if prior is None else prior)
        if not route_slots:
            continue
        start=0
        for s,n in zip(slots,counts,strict=True):
            end=start+n
            cells=[]
            for i in range(start,end):
                a=route_slots[i]
                if a=='53' and i and route_slots[i-1]=='9':
                    a='853'
                if a=='6' and s.text=='63':
                    a='63'
                cells.append(a)
            start=end
            if len(set(cells))==1:
                cells=cells[:1]
            if cells==[s.text] or (cells==['53'] and s.text=='_'):
                continue
            j=places[s.event]
            suffix=words[j].partition('*')
            words[j]=s.bass+':'+'-'.join(cells)+suffix[1]+suffix[2]
            changed[s.event]=[[round(s.d*960),s.role,sorted((pc-s.b)%12 for pc in s.pcs)]]
    if not changed:
        return None
    text=' '.join(words)
    result=figures.read(text,c['key'],meter)
    if result['events']!=src['events']:
        raise ValueError('Pedal changed the bass')
    light={i for i,s in enumerate(result['slots']) if s.event in changed and s.d<=2.5}
    return text,light,changed,src


def read(c,school,florid,light,project,hands,silent,section):
    def play(config,omit):
        return reader.chains(**config,school=school,florid=florid,
                             light=sorted(omit),projection=project)
    options=dict(hands=hands,silent=silent,section=section)
    proposal=None
    if not (hands or silent or light or section or florid<=0):
        proposal=propose(c)
    if proposal:
        text,protected,changed,src=proposal
        internal=dict(c,text=text)
        # Give form memory the literal source. The existing reader still
        # records observations from the actual performed actions and joins.
        with reader._LOCK:
            identity=form106.identity
            def written(p,a,b,seq):
                seq=seq.copy()
                if b-a==len(src['events']):
                    for j,row in changed.items():
                        seq[a+j]=row
                return identity(p,a,b,seq)
            with patch.object(form106,'identity',written):
                try:
                    # A committed entrance may require a grip outside the
                    # opening register. Preserve the native entrance guide.
                    incoming=(c.get('continuation') or {}).get('after')
                    with nullcontext() if incoming else pedal.support(dict(internal,**options)):
                        p=play(internal,protected)
                    report=figcheck.check(' | '.join([src['text']]*c.get('passes',1)+
                         ([c['finish']] if c.get('finish') else [])),src['sig'],p['events'],.01)
                    if report['bass']['pitches_and_onsets_match'] and not report['misses']:
                        return p
                except (ValueError,voice15.Blocked,AssertionError,RuntimeError):
                    # A declined voicing goes back to the ordinary score at
                    # this same seed, with every native check still active.
                    pass
    with pedal.support(dict(c,**options)) as occupied:
        return play(c,light|occupied)

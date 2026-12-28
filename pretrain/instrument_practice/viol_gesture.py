"""Bass viol contact scheduler. All distances in metres, all times in seconds.

A cross-call hand contains no absolute timestamps. See VIOL.md for sources and
explicit performance assumptions. This module emits sample choices, never audio.
"""
from math import ceil, hypot, isfinite

from hands import SCALE_MM, fingering, frame, fret_mm, hand_release, pitches, reachable

SCALE = SCALE_MM['viol']/1000
HAIR = .600
TENSION_KGF = (8., 7.6, 7.2, 6.6, 6.64, 6.63)
TURN = .025


def _valid(condition, message):
    if not condition:
        raise ValueError('Viol: ' + message)


def _contact(grip):
    shape = tuple(tuple(cf) for cf in grip)
    _valid(1 <= len(shape) <= 2 and all(len(cf) == 2 for cf in shape), 'one or two strings')
    _valid(all(type(c) is type(f) is int for c,f in shape) and reachable('viol',shape),
           'outside the tied frets, adjacent strings or finger span')
    fingers = fingering(shape)
    contacts = []
    for (course, fret), finger in zip(shape, fingers):
        # Clearance at the target fret on a linearly rising action. The
        # transverse load is the sum of the two tension components there.
        x = fret_mm('viol',fret)/1000
        length = SCALE-x
        h = .00045 + .0055*x/SCALE if fret else 0.
        load = 0. if not fret else 9.80665*TENSION_KGF[course-1]*(
            h/hypot(x, h) + h/hypot(length, h))
        contacts.append(dict(course=course, fret=fret, finger=finger,
                             length_m=length, stop_n=load,
                             damp_s=.009 if not fret else .016+.005*load))
    return shape, contacts


def rest(state, duration):
    """Accrue off-string time, including across a transport cut. No teleport."""
    _valid(isfinite(duration) and duration >= 0, 'invalid rest')
    if not state or duration == 0:
        return state
    return dict(state, idle=state['idle']+duration, run=0)


def _start(shape, contacts, state, span, connected, strong, prepare_s=0.):
    center = sum(c for c, _ in shape)/len(shape)
    force = max(c['stop_n'] for c in contacts)
    neck = fret_mm('viol',frame(shape))/1000 if force else 0.
    if not state:
        return 0., 1, 0., False, neck, 0.
    pos, prev, idle = state['pos'], state['direction'], state['idle']
    _valid(0 <= pos <= HAIR and prev in (-1, 1) and isfinite(idle) and idle >= 0
           and 0 < state['speed'] <= .34 and 0 <= state['run'] <= 3
           and isfinite(state['span']) and state['span'] > .01
           and 0 <= state['neck'] <= SCALE, 'bad bow state')
    last, _ = _contact(state['shape'])
    plane = last[:1] if state.get('singleExit') else last
    across = abs(center-sum(c for c, _ in plane)/len(plane))
    crossing = .016*across
    # Retain hand position on open strings. A new stopped string must be seated.
    shift = abs(neck-state['neck'])/1.65 if neck and state['neck'] else 0.
    # On an uninterrupted open course the stopping hand can move along
    # the neck before the next bow. Do not pre-seat a finger on the string.
    if prepare_s and len(last)==1 and not last[0][1] and len(shape)==2:
        shift = max(0., shift-min(prepare_s,state['span']))
    press = .006+.007*force if force and shape != last else 0.
    hand_time = max(shift+press, hand_release('viol',last,shape))
    slur = (connected and not strong and 0 < state['run'] < 3 and idle <= .035
            and len(last) == len(shape) == 1 and not across and not shift
            and 0 < abs(last[0][1]-shape[0][1]) <= 3 and max(span,state['span']) <= .65)
    wait = max(0., max(crossing, hand_time, 0. if slur else TURN)-idle)
    if slur:
        # Include the short, lightened connection in finite bow travel.
        through = pos + prev*state['speed']*(idle+wait)
        if 0 <= through <= HAIR and (HAIR-through if prev > 0 else through) >= .17*span:
            return through, prev, wait, True, neck or state['neck'], crossing
        wait = max(wait, TURN-idle)

    # A pause can recover hair toward the beginning of a strong push stroke.
    # Ordinary separate strokes reverse. A near-end bow may rearticulate in
    # the same direction rather than spend an entire long note on a few mm.
    direction = -prev
    if idle >= .14:
        pos = max(0., pos-.90*(idle-.06))
        direction = 1 if pos < HAIR*.55 else -1
    available = HAIR-pos if direction == 1 else pos
    if available < min(.22, .17*span):
        direction *= -1
    return pos, direction, wait, False, neck or state['neck'], crossing


def play(grip, start, span, state=None, *, connected=False, strong=False, lift=None, echo=False,
         allow_return=None, prepare_s=0.):
    """Return wire notes, inspectable stroke info and the next JSON hand.

    'lift' is the absolute (leave upper string, rejoin it) pair for a division.
    An infeasible lift is declined without sacrificing the bass.
    """
    _valid(isfinite(start) and isfinite(span) and start >= 0 and .01 < span <= 3600,
           'invalid interval')
    _valid(isfinite(prepare_s) and prepare_s>=0., 'invalid preparation time')
    shape, contacts = _contact(grip)
    pos, direction, wait, slur, neck, crossing = _start(
        shape, contacts, state, span, connected, strong,prepare_s)
    onset = start+wait
    # A stopped note damps under the finger before it comes off the fret.
    # Spend the remaining gap off the string on detached strokes.
    gaps = [min(.20*span, c['damp_s'] + (0. if connected or lift else .07*min(span, 1.)))
            for c in contacts]
    end = start+span-min(gaps)
    _valid(start+span-max(gaps)-onset > .010, 'insufficient time for string or hand change')

    # Tangential hair velocity differs from the angular crossing motion. A
    # double stop shares the same hair path. Spend it once, not per pitch.
    drive = max(.14, .49 + .21*bool(strong) - .09*bool(connected) - .15*slur - .18*echo)
    speed_goal = .14 + .20*drive + .018*(len(shape)-1)
    floor = .11 + .043*drive + .009*(len(shape)-1)
    room = HAIR-pos if direction > 0 else pos
    duration = end-onset
    turns = max(0, ceil((floor*duration-room)/(HAIR+floor*TURN)))
    capacity = room + turns*HAIR
    speed = min(speed_goal, capacity/(duration-turns*TURN))
    _valid(speed >= floor-1e-10 and room > 0, 'insufficient bow travel')
    info = dict(bow=direction, slur=slur, division=False, strokes=[], contacts=contacts,
                crossing_s=crossing, delay_s=wait, neck_m=neck)
    keys = pitches('viol', shape)
    notes = []
    for i in range(turns+1):
        # Each reversal has a brief deceleration and reset. The first stroke
        # may cover a shorter distance than the following ones.
        off = end if i == turns else onset+(room if i == 0 else HAIR)/speed
        after = pos + direction*speed*(off-onset)
        _valid(-1e-8 <= after <= HAIR+1e-8, 'bow ran out')
        after = min(HAIR, max(0., after))
        pressure = drive + (.055 if direction == 1 else -.055) + .08*(len(shape)-1)
        intensity = pressure*(speed/speed_goal)**.5
        dynamic = 0 if intensity < .37 else 2 if intensity >= .64 else 1
        info['strokes'].append(dict(on=onset, off=off, direction=direction, speed_m_s=speed,
                                    pressure=pressure, dynamic=dynamic, position=[pos, after]))
        for j, ((course, fret), key) in enumerate(zip(shape, keys)):
            tag = 2*course + int(direction < 0) + 16*dynamic + 64*int(slur and i == 0) + 128*int(fret == 0)
            stop = off if i < turns else start+span-gaps[j]
            if j and lift and onset+.055 <= lift[0] and lift[0]+.055 <= lift[1] <= stop-.055:
                if allow_return is not None and not allow_return(key,lift[1],stop):
                    if i!=turns:
                        # A later reversal still needs both contacts. Decline
                        # the optional lift and let the caller replay plain.
                        notes.append([key,onset,stop,tag])
                        continue
                    # The stopped hand stays in place, but the bow finishes
                    # on the bass alone. Count travel up to its actual release.
                    notes.append([key,onset,lift[0],tag])
                    info['upperExit'] = lift[0]
                    off = start+span-gaps[0]
                    after = pos + direction*speed*(off-onset)
                    _valid(-1e-8 <= after <= HAIR+1e-8, 'bow ran out')
                    after = min(HAIR, max(0., after))
                    info['strokes'][-1].update(off=off,position=[pos,after])
                else:
                    notes.extend(([key,onset,lift[0],tag], [key,lift[1],stop,tag|64]))
                    info['division'] = True
            else:
                notes.append([key,onset,stop,tag])
        pos = after
        if i < turns:
            direction *= -1
            onset = off+TURN
    hand = dict(pos=pos, direction=direction, speed=speed, idle=min(gaps),
                run=state['run']+1 if slur else 1, span=span, neck=neck,
                shape=[list(cf) for cf in shape])
    if 'upperExit' in info:
        hand.update(singleExit=True,idle=gaps[0])
    return notes, info, hand


def quick_return(notes, info, hand, window, pitch_classes):
    """Divide one sounding stroke without adding hair or changing its final pitch.

    Return a receipt only after both finger changes actually fit. Keep the
    original stroke and state intact if either contact cannot be prepared.
    """
    if len(hand['shape']) != 1 or info['slur'] or info['division']:
        return None
    course, fret = hand['shape'][0]
    if fret > 4 or hand['neck'] > fret_mm('viol',1)/1000 + 1e-8:
        return None
    leave, back = window
    key, on, off, tag = notes[-1]
    if min(leave-on,back-leave,off-back) < .095:
        return None
    # The third above a root, or the root below an inversion. The hand
    # remains in first position. No chromatic infilling or new harmony.
    for step in (3,4,-3,-4):
        f = fret+step
        if not 0 <= f <= 4 or (key+step)%12 not in pitch_classes:
            continue
        _, (contact,) = _contact(((course,f),))
        gap1 = .006+.007*contact['stop_n']
        gap2 = .006+.007*info['contacts'][0]['stop_n']
        if min(leave-gap1-on, back-gap2-leave) < .085:
            continue
        if fret and f and abs(fret_mm('viol',f)-fret_mm('viol',fret)) > 118:
            continue
        other_tag = (tag | 64) & ~128
        if not f:
            other_tag |= 128
        notes[-1:] = [[key,on,leave-gap1,tag], [key+step,leave,back-gap2,other_tag],
                      [key,back,off,tag|64]]
        hand.update(run=3, neck=fret_mm('viol',1)/1000)
        info.update(division=True,neck_m=hand['neck'])
        return dict(pitch=key+step,contact=contact,on=leave,back=back,
                    seat_s=[gap1,gap2])
    return None

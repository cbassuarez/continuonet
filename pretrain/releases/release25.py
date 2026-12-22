"""Preserve a moving key's release relative to the attack that survived.

Do this inside the proposal. Nothing edits MIDI after the hand has played.
The onset scheduler, ornament timings and final release of the phrase are
left alone. No trained duration prediction is used here.
"""
MODES=('trace','survivor','repair')
def stretch(kb,s,t,d,line,indices,on,notes,j,off,trim,held):
    mode=kb.right.release25
    if held or j+1==len(on):return off
    a,z=on[j:j+2]
    if z<=a or kb.sec(z-a)>.455 or kb.sec(z-a)<.072:return off
    source=indices[j];following=indices[j+1]
    if not source<following:return off
    # The old end may belong to an onset that never fit on the instrument.
    # Keep an intentional break in the supplied material when losing a note.
    unit=line[source+1][0]-line[source][0]
    if unit<=0:return off
    separation=max(0,line[source+1][0]-line[source][1])
    lost=following-source-1
    continuous=all(kb.sec(line[k+1][0]-line[k][1])<=.045 for k in range(source,following))
    carry=lost and continuous
    # A quantized attack kept its former absolute release. For a continuing
    # figure the inherited separation and a second lift can consume the note.
    duration=kb.sec(off-a);air=kb.sec(z-off)
    fraction=(off-a)/(z-a)
    collapsed=duration<.09 and air>.035 and fraction<.60
    if not(carry or collapsed):return off
    m=notes[j]
    # Do not join a genuinely sparse donor across a measured rest. Repeated
    # recalls of a tiny projected duration are different from an authored rest.
    log=kb.memory.log[-1]
    decision=next((x for x in reversed(log.get('choices',())) if x['decision_tick']<=t),None)
    from_key=bool(decision and decision['source']is not None)
    # Only give a restored key time until the real next attack. Keep the
    # original finger lift once. A new non-chord tone has its shorter cap.
    if carry:
        silence=max(trim,separation)
        cause='discard'
    elif collapsed and (continuous or from_key):
        silence=trim
        cause='clipped'
    else:return off
    proposal=z-silence
    if m%12 not in s.pcs:proposal=min(proposal,a+kb.ticks(.182))
    # Never consume the mechanical return time of a repeated pitch.
    for l in range(j+1,len(on)):
        if notes[l]==m:
            proposal=min(proposal,on[l]-kb.ticks(.052))
            break
    if proposal<=off:return off
    changed=mode=='repair'or (mode=='survivor'and cause=='discard')
    info=dict(reason=cause,at=t+a,key=m,next_key=notes[j+1],until=t+z,old=t+off,
              proposed=t+proposal,lost=lost,from_key=from_key,changed=changed)
    kb.right.log[-1].setdefault('release25',[]).append(info)
    return proposal if changed else off

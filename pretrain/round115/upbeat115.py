"""Read a complementary pair of short bars. Elapsed time remains zero-based."""


def opening(ts,events,length,meter):
    if not ts or ts[0]=='|' or '|' not in ts:return 0
    tol=1e-7
    bars=round(length/meter)
    if bars<2 or abs(length-bars*meter)>tol:return 0
    # Do not treat an isolated terminal double bar as a new measure.
    marks=[]
    j=0
    for token in ts:
        if token!='|':j+=1
        elif j<len(events):marks.append(events[j][1])
    if not marks or not tol<marks[0]<meter-tol:return 0
    for x in marks[1:]:
        if abs(x-marks[0]-round((x-marks[0])/meter)*meter)>tol:return 0
    return meter-marks[0]


def align(slots,offset,meter):
    for s in slots:
        beat=(s.t+offset)%meter
        s.beat=0. if min(beat,meter-beat)<1e-7 else beat


def sources(score,passes,tail,meter):
    """A repeat bar is not another downbeat. A preview may stop inside the bar."""
    rows=[score]*passes
    offset=score['slots'][0].beat
    if tail:
        if offset:
            # The first notes of the preview have no barlines. Preserve a
            # hold or a figure change across the following real downbeat.
            align(tail['slots'],offset,meter)
        rows.append(tail)
    if not offset:return rows,' | '.join(q['text']for q in rows)
    words=[];t=0.
    for q in rows:
        events=iter(q['events'])
        for word in q['text'].replace('|',' ').split():
            x=(t+offset)%meter
            if min(x,meter-x)<1e-7:words.append('|')
            words.append(word)
            t+=next(events)[2]
    return rows,' '.join(words)


def edges(env,cuts):
    offset=env.sl[0].beat
    if not offset:return cuts(env.qlen,env.meter)
    return [0.,*(x-offset for x in cuts(env.qlen+offset,env.meter)[1:])]

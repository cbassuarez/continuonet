"""Retime a single rising grip which the ordinary player already chose."""
import keyaudit
from r024 import ledger24
from r024.strokes import strokes24
from r025.opening import execute25
from r031 import commit31
from r042 import memory42
from r048 import upper48


def first(p,raw):
    notes,tempo,ppq=raw
    clock=keyaudit.clock(tempo)
    blocked=memory42.protected(p)
    for i,s in enumerate(p['structure']):
        j=s['event']
        if s['part'] or j in blocked or commit31.preview(j):
            continue
        try:
            strokes24._group(p,i,'rise')
        except strokes24.Decline:
            continue
        start=round(s['t']*ppq)
        end=round((s['t']+s['d'])*ppq)
        def elapsed(k):
            return (clock(k)-clock(start))/960000000
        duration=elapsed(end)
        if duration<.45:
            continue
        hits=[(m,elapsed(a),elapsed(b)) for a,b,m,h in notes if h==2 and start<=a<end]
        opening=execute25.observed(s['b'],duration,hits)
        if opening and opening[0]=='up':
            return j


def apply(p,request):
    import reader
    if p['instrument']!='harpsichord' or p['round024'].get('memory42',{}).get('status')=='accepted':
        return p
    raw=keyaudit.decode(reader.verified51(p))
    j=first(p,raw)
    if j is None:return p
    try:
        q=upper48.offer(p,dict(mode='rise',event=j),request,None)
        log=q['strokes24']
        if not log['applied']:return p
        data=reader.verified51(q)
        other=keyaudit.decode(data)
        if (memory42.observations(p,raw)!=memory42.observations(q,other)
                or first(q,other)!=j):
            return p
        log['automatic52']=True
        q['round024']['evidence']=ledger24.evidence(q)
        strokes24.verify(q)
    except (ValueError,AssertionError):
        return p
    return q

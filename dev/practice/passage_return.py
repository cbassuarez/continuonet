"""Test an answer to actually committed pitches on a repeated slow bass.

CONTINUONET_ROUND=115 CONTINUONET_PASSAGGI=1 .venv/bin/python -IB dev/practice/passage_return.py
This diagnostic supplements the pinned local study. It is separate from its browser mount.
"""
from collections import defaultdict
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_joins import LOCAL, load, request, stream


def overlaps(c,played):
    """Compare subsequent taps only. The attack of the chord is an obligation."""
    pairs=list(zip(c['keys'][1:],c['attack'][1:],strict=True))
    matched=sum(any(abs(on-tick)<=60 for on in played[m]) for m,tick in pairs)
    return len(pairs)>=4 and matched>=max(4,len(pairs)*.65)


@contextmanager
def returning(api,trace):
    import passaggi
    from r106 import form106
    current=api['_passage_read']
    original=passaggi.candidates

    def consult(c,*args):
        cont=c.get('continuation') or {}
        previous=form106.past(cont)
        if not previous or c.get('passes',1)!=1:
            return current(c,*args)
        words=c['text'].replace('|',' ').split()
        if previous['score']!=api['_terminal_identity'](c,words,c['text']):
            return current(c,*args)
        body=cont['after']['body']
        start=body['starts'][-1]
        played=defaultdict(list)
        for r in body['physical']['rows']:
            if r['track']==2 and r['tick']>=start:
                played[r['pitch']].append(r['tick']-start)

        def answer(p,i,events,amount):
            live=list(original(p,i,events,amount))
            if len(live)<2 or p.env.sl[i].event>=len(words):
                yield from live
                return
            other=[c for c in live if not overlaps(c,played)]
            if 0<len(other)<len(live):
                trace.add((len(previous['past']),i,len(live),len(other)))
                yield from other
            else:yield from live

        with api['reader']._LOCK,patch.object(passaggi,'candidates',answer):
            return current(c,*args)
    try:
        api['_passage_read']=consult
        yield
    finally:
        api['_passage_read']=current


def main():
    if not __debug__:raise RuntimeError('Use assertions')
    api,info=load(None)
    assert '_passage_read' in api
    base=dict(request(),seed=71111,closing='key')
    prior=json.loads((LOCAL/'passage_joins.json').read_text())
    assert not prior['failures'] and prior['session']==info['session'] and prior['spec']==base
    issued=[]
    for _ in range(2):
        report=dict(**info,stream=[],spec=base)
        trace=set()
        with returning(api,trace):stream(api,base,report)
        report['proposalsAcrossRetries']=sorted(trace)
        assert report['stream'][0]==prior['stream'][0]
        issued.append(report)
    assert issued[0]==issued[1]
    report['controlDistinct']=prior['distinctPasses']
    report['identicalReplay']=True
    (LOCAL/'passage_return.json').write_text(json.dumps(report,indent=1)+'\n')
    print(prior['distinctPasses'],report['distinctPasses'],report['verified'],len(trace))


if __name__=='__main__':main()

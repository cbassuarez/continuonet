"""Offline matched probes with explicit omission instructions.

Use in a dedicated single-threaded take generator inside the R024 package.
Do not install as a runtime policy. The public reader still generates and
verifies each performance. The two scoped hooks supply the experimental
tempo and left-hand proposals before the ordinary solver.
"""
from collections import defaultdict
from contextlib import contextmanager

TEXT='C3*1 E3*1 A2*1 | F2*1 D3*1 G2*1 | A2*1 C3*1 F2*1 | D3*1 F2*1 G2*1'
MPQ=750000


def options(pulse=None,seed=241401):
    """The same eight opportunities per pulse. The separate finish stays plain."""
    cfg=dict(text=TEXT,key='C',meter='3/4',finish='C3*3',passes=2,bpm=80,seed=seed,
             timing='micro',instrument='harpsichord',school='continuo',florid=1)
    if pulse is None:
        cfg['style']='unspecified'
    else:
        if type(pulse) is not int or pulse not in (1,2,3):
            raise ValueError('Choose pulse 1, 2 or 3')
        cfg['rh_options']=dict(omit=[i for i in range(25) if i==24 or i%3!=pulse-1])
    return cfg


@contextmanager
def _control(module,name,function):
    original=getattr(module,name)
    try:
        setattr(module,name,function)
        yield
    finally:
        setattr(module,name,original)


def triplet(reader,seed=241401):
    """Three full verified performances, keyed by pulse. No fallback or retry."""
    import grips04,play
    with reader._LOCK:
        perform,choose=play.perform,grips04.choose
        def fixed(*a,**kw):
            return perform(*a,**dict(kw,clock33=[MPQ]*25))
        with _control(play,'perform',fixed):
            base=reader.round024(**options(seed=seed))
            original=reader.verified24(base)
            q=reader.performance(base)
            if not q['tempo'] or any(v!=MPQ for t,v in q['tempo']):
                raise ValueError('Expected a constant tempo')
            left=defaultdict(list)
            for n in q['contacts']:
                if n['hand']=='L':
                    left[n['slot']].append((n['start'],n['stop'],n['pitch'],'L',n['kind'],True))
            def proposal(p,i,events,quiet):
                return [n for n in choose(p,i,events,quiet) if n[3]!='L'] + left[i]
            def controls(data):
                return (data['tempo'],data['registration'],
                        [(s['start'],s['stop'],s['bass'],s['figure']) for s in data['slots']],
                        sorted((n['start'],n['stop'],n['track'],n['pitch']) for n in data['contacts']
                               if n['hand']=='L'))
            source=controls(q)
            results={}
            lines=set()
            with _control(grips04,'choose',proposal):
                sham=reader.round024(**options(seed=seed))
                if reader.verified24(sham)!=original:
                    raise ValueError('Baseline replay changed MIDI')
                for pulse in (1,2,3):
                    cfg=options(pulse,seed)
                    p=reader.round024(**cfg)
                    reader.verified24(p)
                    data=reader.performance(p)
                    omit=cfg['rh_options']['omit']
                    if controls(data)!=source or p['round024']['omit']!=omit:
                        raise ValueError('A matched control changed',pulse)
                    right=[n for n in data['contacts'] if n['track']==2]
                    if any(n['slot'] in omit and n['kind'] not in ('place','spread','resolution') for n in right):
                        raise ValueError('An omitted slot acquired a free gesture',pulse)
                    lines.add(tuple(sorted((n['start'],n['pitch']) for n in right)))
                    results[pulse]=p
            if len(lines)!=3:
                raise ValueError('Three distinct upper attack sequences required')
            return results

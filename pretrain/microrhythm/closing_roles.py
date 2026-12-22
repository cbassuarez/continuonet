"""Source-directed decisions before ornament retrieval.

An application supplies a metrical phrase and an agreed role. No automatic
detection of a soloist, fermata, or cadence based only on bass motion.
"""
import passaggi
from passaggi import OUT,save


def instruction(kind,*,owns_line=True,cue=None,trill=False,after_notes=False,
                short_falling=False,dotted_up=False):
    if kind=='division':
        return dict(layer='division' if owns_line else None,pulse='keep',suffix='none')
    if kind not in ('close','solo-fermata'):raise ValueError(kind)
    if kind=='solo-fermata':
        # CPE II, XXX. Releasing the six-four to the triad on V is a
        # different event from proceeding to the final bass.
        if owns_line:return dict(layer=None,pulse='free solo outside this model',suffix='none')
        state={None:'wait','intermediate-trill':'wait','closing-cue':'resolve on dominant',
               'arrival':'resume'}
        return dict(layer=None,pulse=state[cue],suffix='none')
    # CPE I, II.3, §§13–16. A following written group can already do
    # the work of the suffix. Never allocate another turn on top of it.
    suffix='none'
    if owns_line and trill:
        suffix=('written' if after_notes else 'omit' if short_falling else
                'slight lift' if dotted_up else 'join')
    return dict(layer='cadence' if owns_line and suffix not in ('written','omit') else None,
                pulse='keep',suffix=suffix)


def options(kind,tonic,start,span,*,register=(48,84),books=passaggi.BOOKS,**setting):
    rule=instruction(kind,**setting)
    if not rule['layer']:return []
    return passaggi.choices(tonic,start,span,register=register,books=books,purpose=rule['layer'])


def test():
    results={}
    for kind in ('close','division'):
        choices=options(kind,74,-1,60/72,register=(70,76))
        assert choices and all(x['purpose']==('division' if kind=='division' else 'cadence') for x in choices)
        results[kind]=[x['id'] for x in choices]
        assert not options(kind,74,-1,60/72,owns_line=False)
        assert not options(kind,74,-1,.06)
    assert not set(results['close'])&set(results['division'])
    tail=next(x for x in options('close',74,-1,1.5) if x['id']=='bovicelli-32-10')
    assert [x['pitch'] for x in tail['after']]==[76,74,74]
    assert [x['seconds'] for x in tail['after']]==[2.25,2.625,3.]
    results['fermata']=[instruction('solo-fermata',owns_line=False,cue=c)['pulse']
                         for c in (None,'intermediate-trill','closing-cue','arrival')]
    assert results['fermata']==['wait','wait','resolve on dominant','resume']
    tests=[{},dict(after_notes=True),dict(short_falling=True),dict(dotted_up=True)]
    results['suffix']=[instruction('close',trill=True,**kw)['suffix'] for kw in tests]
    assert results['suffix']==['join','written','omit','slight lift']
    for kw in tests[1:3]:assert not options('close',74,-1,1.,trill=True,**kw)
    save(OUT/'context/decisions.json',results)


if __name__=='__main__':test()

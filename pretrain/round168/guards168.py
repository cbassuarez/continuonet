"""Failure protocol, cut semantics, native retry handoff and context release."""
from copy import deepcopy
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import mount,play,L,SOURCE


def exercise(v):
    spec,fn=mount(v,staged=True)
    import reader
    from r168 import plain168 as p
    actual=json.loads(SOURCE.read_bytes())
    c=dict(actual['jobs'][3],seed=actual['jobs'][1]['seed'],tries=1)
    r,proposal=play(fn,c)
    assert r['seed']==708940
    # Probe an unavailable final path without mutating the native verified material.
    bad=deepcopy(proposal)
    bad['structure'][3]['voicing']=(65,69,74)
    assert p.substituted(bad)
    traces={}
    def simulation(callback):
        active=[]
        @p.rehearse
        def read():
            active.append(p.active())
            if len(active)==1:return bad
            return callback()
        try:return read()
        finally:assert active==[False,True]and not p.active()
    def fail(error):raise error
    for name,cb in (
      ('declined',lambda:fail(ValueError('Infeasible replacement'))),
      ('stale',lambda:bad),
      ('changed',lambda:dict(proposal,seed=probe_seed)),
    ):
        probe_seed=proposal['seed']+1
        try:simulation(cb)
        except reader.NoReading as exc:
            assert exc.args[0]=='No verified reading'and exc.args[1][0]['stage']=='literal168'
            traces[name]=exc.args
        else:raise AssertionError('Rehearsal should have declined')
    for e in (reader.NoReading('Earlier stage'), AssertionError('Unexpected assertion')):
        try:simulation(lambda:fail(e))
        except (ValueError,AssertionError)as exc:assert exc is e
        else:raise AssertionError('Exception was lost')
    assert simulation(lambda:proposal) is proposal
    # Event three may follow any number of slots. A preceding split event must
    # not make an actually issued fourth bass look like unused preview.
    bad['structure'].insert(1,deepcopy(bad['structure'][0]))
    for q,answer in ((None,True),(0,True),(3,False),(4,True),(8,True),('3',True)):
        bad['round024']['join29']['keep']=q
        assert p.substituted(bad)==answer
    del bad['round024']['join29']['keep']
    assert p.substituted(bad)
    del bad['round024']['join29']
    assert p.substituted(bad)
    # A malformed user-supplied cut must still be rejected upstream.
    for cut in (0,11,'3',-2):
        r,x=play(fn,dict(c,continuation=dict(after=None,keep=cut)))
        assert x is None and 'cut' in r['error'].lower(),r.get('error')
    report=dict(rejections=traces,no_masked_errors=True,cut_trials=8,malformed_cuts=4,
                reset_after_all_trials=True,valid_rehearsal=True)
    (L/f'guard-{v}.json').write_text(json.dumps(report,indent=1))
    print(report)
if __name__=='__main__':exercise(sys.argv[1])

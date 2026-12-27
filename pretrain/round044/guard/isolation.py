"""Re-enter explicit study during a real 74 backward plan, then force comparison refusals."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inputs as f
from audit import reset,review


def run(player):
    seal=f.enter(player)
    import reader
    from r043 import rehearse43
    from r044 import back44
    saved=f.oldguard.hooks()
    cfg=f.CASES[74]['cfg']
    marked=dict(f.options())['study']
    prior=f.load(f.REF)['records']['study']
    expected=f.load(f.HERE/(seal[:12]+'-directions.json'))['rows'][0]
    def exact():
        reset()
        assert saved==f.oldguard.hooks()
    class Interrupted(Exception):pass
    entered=Event()
    classified=Event()
    old_classify=rehearse43.ordinary
    old_plan=back44.plan
    hit=[]
    def interrupt(e,i,row,protect):
        ctx=back44._active.get()
        if not ctx or i not in ctx[0]:
            return old_plan(e,i,row,protect)
        assert i==18 and rehearse43.fresh() and f.oldguard.hooks()!=saved
        hit.append(i)
        entered.set()
        assert classified.wait(60)
        raise Interrupted()
    def observe(options):
        result=old_classify(options)
        if options.get('study') and not classified.is_set():
            assert entered.is_set() and not result and back44._active.get() is None
            assert f.oldguard.hooks()!=saved
            classified.set()
        return result
    def first():
        reset()
        try:reader.chains(**cfg)
        except Interrupted:pass
        else:raise AssertionError('interrupt swallowed')
        reset()
    def second():
        assert entered.wait(60)
        reset()
        p,v=f.prior.proof.request(marked,None)
        assert 'back44' not in p['round024'] and f.prior.snap(p,v)==prior
        reset()
        return p['round024']['evidence']
    with patch.object(back44,'plan',interrupt),patch.object(rehearse43,'ordinary',observe):
        with ThreadPoolExecutor(max_workers=2) as pool:
            a=pool.submit(first)
            b=pool.submit(second)
            a.result(timeout=120)
            evidence=b.result(timeout=120)
    assert hit==[18] and back44.plan is old_plan and rehearse43.ordinary is old_classify
    exact()

    # Keep the comparison failure separate from the interruption path. Fail
    # planning after establishing the exact active targets on each attempt.
    preserve=back44.preserve
    refusals=[]
    @contextmanager
    def refuse(first,missing):
        with preserve(first,missing) as reason:
            assert set(back44._active.get()[0])=={18}
            refusals.append(True)
            if reason==[]:raise ValueError('forced backward planning refusal')
            yield reason
    with patch.object(back44,'preserve',refuse):
        p,v=f.prior.proof.request(cfg,None)
        t=p['round024']
        assert t['back44']['unresolved'] and t['rehearsal43']['mode']=='unresolved'
        assert t['sha256']==f.OLD[74]['midi'] and f.prior.snap(p,v)['failures']
        standalone=len(refusals)
        assert standalone>0
        exact()
        try:reader.chains(**cfg,continuation={})
        except reader.NoReading:pass
        else:raise AssertionError('faulty committed reading')
        assert len(refusals)>standalone
    exact()
    p,v=f.prior.proof.request(marked,None)
    assert p['round024']['evidence']==evidence and f.prior.snap(p,v)==prior
    exact()
    p,v=f.prior.proof.request(cfg,None)
    result=review(74,p,v)
    assert f.prior.proof.serial(result)=={k:r for k,r in expected.items() if k!='paired'}
    exact()
    # The outgoing finger can differ from the finger that attacked the key.
    k,=result['restored']
    t=k['edge']
    m,n=k['motion'][-2:]
    before,=[r for r in v['assignments'] if r['track']==2 and r['pitch']==m and r['end']==t]
    after,=[r for r in v['assignments'] if r['track']==2 and r['pitch']==n and r['tick']==t]
    release=before.get('transfer',{}).get('fingers',[before['finger']])[-1]
    assert release!=after['finger']
    return dict(seal=seal,script=f.sha(Path(__file__).read_bytes()),index=74,interrupted=hit,
                concurrent_and_serial_study_equal=True,ordinary_reproduced=result['midi'],
                refusals=dict(standalone=standalone,transport=len(refusals)-standalone,
                              fallback=f.OLD[74]['midi'],unresolved=True,transport_declined=True),
                terminal=dict(tick=t,attacking=[before['finger'],after['finger']],outgoing=release,
                              transfer=before.get('transfer')))


if __name__=='__main__':
    summary=run(sys.argv[1])
    (f.HERE/(summary['seal'][:12]+'-isolation.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(summary)

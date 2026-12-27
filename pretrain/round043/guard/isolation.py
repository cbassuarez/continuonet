"""Synchronize two callers inside an interrupted native reservation, then replay."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from threading import Event
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c
from run import initial,hooks,reset,verify


def exercise(player):
    seal=c.enter(player)
    import reader
    from r028 import ground28
    from r043 import rehearse43
    from r024.ledger24 import fingerprint
    expected=initial()
    jobs=dict(c.cases())
    seed=420117
    ordinary=c.CASES[seed]
    study=jobs['option-reference'][0]
    old=expected['fault-'+str(seed)][0]
    saved=hooks()
    def restore():
        reset()
        assert saved==hooks()
    def take(cfg):
        p,v=c.proof.request(cfg,None)
        record=verify(p,v)
        return p,c.snap(p,v),record
    before,base,log=take(ordinary)
    assert not base['failures'] and base['midi']!=old['midi'] and log['rehearsal']
    restore()
    class Stop(Exception):pass
    entered=Event()
    other=Event()
    seen=[]
    original=ground28.schedule
    normal=rehearse43.ordinary
    @contextmanager
    def wrapped(first,*args,**kw):
        with original(first,*args,**kw):
            if 'round024' in first and first.get('seed')==seed:
                assert rehearse43.fresh() and saved!=hooks()
                seen.append('fresh reservation hooks active')
                entered.set()
                assert other.wait(60)
                raise Stop('interrupt during planning')
            yield
    def classify(kw):
        plain=normal(kw)
        if kw.get('study') and entered.is_set() and not other.is_set():
            assert not plain and not rehearse43.fresh() and saved!=hooks()
            seen.append('study classified during reservation')
            other.set()
        return plain
    def interrupted():
        reset()
        try:reader.chains(**ordinary)
        except Stop:pass
        else:raise AssertionError('interruption was swallowed')
        reset()
        return True
    def concurrent():
        assert entered.wait(60)
        reset()
        p,result,log=take(study)
        reset()
        assert log['rehearsal'] is None
        return result,p['round024']['evidence']
    with patch.object(ground28,'schedule',wrapped),patch.object(rehearse43,'ordinary',classify):
        with ThreadPoolExecutor(max_workers=2) as workers:
            a=workers.submit(interrupted)
            b=workers.submit(concurrent)
            assert a.result(timeout=120)
            result,evidence=b.result(timeout=120)
    restore()
    assert ground28.schedule is original and rehearse43.ordinary is normal
    assert result==expected['option-reference'][0] and len(seen)==2
    again,other_result,extra=take(study)
    assert result==other_result and evidence==again['round024']['evidence']
    restore()

    # Fresh solve exhausted by injected refusal retains the untreated diagnosis.
    # A transported solve cannot claim that it covered the pairing.
    calls=[]
    def reject(*args,**kw):
        calls.append(True)
        raise ValueError('test rejection at the comparison boundary')
    with patch.object(rehearse43,'compare',reject):
        p,s,info=take(ordinary)
        assert calls and info['rehearsal']['mode']=='unresolved' and s==old
        delivered=len(calls)
        try:reader.chains(**ordinary,continuation={})
        except reader.NoReading:pass
        else:raise AssertionError('Incomplete transport accepted')
        assert len(calls)>delivered
    restore()
    # Verify malformed prior, including a validly serialized impossible rank and
    # a genuinely closed performance. Valid prior still works after rejections.
    first,second=jobs['stream-32']
    p,part=c.proof.request(first,None)
    after=c.proof.serial(part['trace']['after'])
    prior=deepcopy(after)
    assert after['body']['owed'] and c.snap(p,part)['token']==expected['stream-32'][0]['token']
    q,next_part=c.proof.request(second,after)
    closed=next_part['trace']['after']
    assert closed['body']['closed'] and next_part['trace']['resolved']==after['body']['owed']
    bad=deepcopy(after)
    bad['body']['owed'][0][0]=3
    bad['digest']=fingerprint(bad['body'])
    tests=dict(closed=dict(after=closed),digest=dict(after=dict(after,digest='damaged')),
               invalid_rank=dict(after=bad),keep=dict(after=after,keep=True),
               malformed=dict(after=after,keep=1,bogus=True))
    errors={}
    for title,request in tests.items():
        unchanged=deepcopy(request)
        try:reader.chains(**dict(second,continuation=request))
        except ValueError as ex:errors[title]=str(ex)[:100]
        else:raise AssertionError(title)
        assert request==unchanged
        restore()
    r,new_part=c.proof.request(second,after)
    assert c.snap(q,next_part)==c.snap(r,new_part) and q['round024']['evidence']==r['round024']['evidence']
    assert prior==after
    restore()
    # Explicit measured recall on the same complete score cannot opt in by
    # stripping its own option before forwarding the request to join29.
    opt=dict(event=1,lag=8,mode='full')
    explicit,held=c.proof.request(dict(ordinary,continuation=dict(recall=opt)),None)
    trace=explicit['round024']
    assert trace['measured30']['status']=='declined' and trace['measured30']['request']==opt
    assert 'memory42' not in trace and 'rehearsal43' not in trace
    linked=c.snap(explicit,held)
    ref=expected['empty-'+str(seed)][0]
    for field in ('midi','tempo','hands','physical','token','resolved','mode','pause'):
        assert linked[field]==ref[field]
    restore()
    new,record,new_log=take(ordinary)
    assert record==base and new_log==log and before['round024']['evidence']==new['round024']['evidence']
    assert reader.verified43(new)==reader.verified43(before)
    restore()
    return dict(seal=seal,seed=seed,script=c.sha(Path(__file__).read_bytes()),interrupted=seen,
                study_exact=True,restored=True,ordinary_midi=base['midi'],rehearsal=log['rehearsal']['mode'],
                exhausted=dict(standalone=delivered,transport=len(calls)-delivered,
                               returned=s['midi'],mode=info['rehearsal']['mode'],transport_declined=True),
                explicit_recall=linked['midi'],invalid=errors,owed=len(after['body']['owed']),continued_token=new_part['trace']['after']['digest'])


if __name__=='__main__':
    result=exercise(sys.argv[1])
    (c.HERE/(result['seal'][:12]+'-isolation.json')).write_text(json.dumps(result,indent=1)+'\n')
    print(json.dumps(result))

"""Interrupt the active mutation, block every extended attempt and recheck in place."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report import c,NEW,load,write,faults,bind


class Stop(BaseException):
    pass


def expect_error(fn,why):
    try:fn()
    except ValueError as exc:
        assert why in str(exc),exc
        return
    raise AssertionError(why)


def interrupt(cfg,slot):
    from r046 import lead46 as lead
    from r043 import rehearse43
    from r044 import back44
    original=lead._lead if slot==10 else lead.short
    def pivot(e,j,protect,targets):
        old=e.path[j] if j+1 in targets else None
        original(e,j,protect,targets)
        if old is not None and e.path[j]!=old:
            assert back44._active.get() and rehearse43.fresh() and lead._retry.get()
            raise Stop(j)
    def short(base,e,i,row):
        was=set(e.enter[i+1])
        original(base,e,i,row)
        if was!=e.enter[i+1]:
            assert rehearse43.fresh() and lead._retry.get()
            raise Stop(i+1)
    old=c.clean()
    name,replace=('_lead',pivot) if slot==10 else ('short',short)
    with patch.object(lead,name,replace):
        try:c.call(cfg)
        except Stop as e:where=e.args[0]
        else:raise AssertionError('No cancellation')
    assert c.clean()==old and getattr(lead,name) is original
    return where


def failure(cfg,base):
    from r046 import lead46 as lead
    import reader
    original=lead.retry
    blocked=[]
    @contextmanager
    def denied():
        with original():
            assert lead._retry.get()
            blocked.append(1)
            raise ValueError('test unavailable')
            yield
    with patch.object(lead,'retry',denied):
        s=c.snapshot(c.call(cfg))
        assert blocked and s['rehearsal']['mode']=='unresolved'
        n=len(blocked)
        old=deepcopy(base)
        refusals=s['rehearsal']['refusals']
        assert len(refusals)>=n and all(v.get('lead46') and
               v['reason']=='test unavailable' for v in refusals[-n:])
        s['rehearsal']['refusals']=refusals[:-n]
        assert s==old
        try:c.call(cfg,continuation={})
        except reader.NoReading as e:
            assert e.args[0]=='No verified reading' and len(blocked)==n*2
        else:raise AssertionError('Should refuse the continued hand')
    return n


def challenge(p):
    import reader
    from r046 import lead46
    line=next(i for i,g in enumerate(p['voicelines']) if g.get('prior'))
    r,m=p['voicelines'][line]['prior']
    t=round(960*p['structure'][line]['t'])
    lead46.check(p,p)
    wrong=deepcopy(p)
    wrong['voicelines'][line]['prior']=((r+1)%3,m)
    expect_error(lambda:lead46.check(p,wrong),'Changed gesture destination')
    expect_error(lambda:reader.verified46(wrong),'Performance or evidence')
    late=deepcopy(p)
    hit,=[n for n in late['fingering']['assignments'] if
          n['track']==2 and n['tick']==t and n['pitch']==m]
    hit['tick']+=1
    expect_error(lambda:lead46.check(p,late),'Changed gesture destination')
    expect_error(lambda:reader.verified46(late),'Performance or evidence')
    false=deepcopy(p)
    false['round024']['rehearsal43']['lead46']=False
    expect_error(lambda:reader.verified46(false),'Performance or evidence')
    return line


def main():
    assert c.install(46)==NEW
    table=c.jobs()
    report={}
    for i in (10,77):
        print('interrupt',i,flush=True)
        cfg,base,new=table[i],load(i,c.OLD),load(i,NEW)
        where=interrupt(cfg,i)
        assert where==(5 if i==10 else 7)
        print('failure',i,flush=True)
        declines=failure(cfg,base['whole'])
        print('recovery',i,flush=True)
        assert c.checkpoint(cfg,study={'mode':'cadence'})==base['controls']['study']
        p=c.call(cfg)
        assert c.snapshot(p)==new['whole']
        slot=challenge(p)
        assert c.snapshot(p)==new['whole']
        report[i]=dict(interrupted_at=where,rejected_attempts_each=declines,
            standalone='same R045 fallback',empty='refused',clean_study=True,clean_ordinary=True,
            altered_promise_slot=slot,destination_challenges=2,evidence_challenges=3)
        print(i,report[i],flush=True)
    for i in (120,124):
        old,new=load(i,c.OLD)['whole'],load(i,NEW)['whole']
        fault,=faults(old)
        assert fault==dict(slot=12,rank=0,key=67,assigned=72,fresh=True)
        assert not faults(new) and all(x['slot']!=12 for x in bind(new))
        report[i]=dict(old_fresh_wrong_rank_detected=True,new_bind_at_slot12=False)
    write(c.HERE/f'{NEW}-isolation.json',report)


if __name__=='__main__':main()

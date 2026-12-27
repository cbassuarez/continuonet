"""Real packaged requests, deliberate corruption, prefix resets and concurrent hand checks."""
from concurrent.futures import ThreadPoolExecutor
import json,sys,os
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare
from compare import panel,history


def refuse(fn,word):
    try:
        fn()
    except ValueError as e:
        if word.lower() not in str(e).lower():
            raise
        return
    raise AssertionError('Invalid request passed')


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,play,keyaudit
    from r025.returns import echo25
    from r027 import memory27 as m
    assert reader.round027 is reader.continuo is reader.chains
    assert (player/'r027/state.bin').read_bytes()==(HERE.parents[1]/'local/round027/precision/post8').read_bytes()
    orig=play.perform
    cfg=panel.config('steps',25137)
    base=reader.chains(**cfg)
    start=base['round024']['sha256']
    query=dict(event=20,lag=8,state='full')
    bad=[(dict(query,state='unsupported'),'control'),(dict(query,event=11,lag=16),'8 or 16'),
         (dict(query,event=True),'8 or 16'),(dict(query,hide=0),'8 or 16'),
         (dict(query,trace=True),'8 or 16'),(dict(query,event=25),'outside')]
    for r,msg in bad:
        refuse(lambda:reader.chains(**cfg,repeat=r),msg)
    refuse(lambda:reader.chains(**cfg,clauses=[8],repeat=query),'experiment')
    refuse(lambda:reader.chains(**cfg,repeat=query,pince={}), 'experiment')
    assert echo25._active.get() is None and orig is play.perform
    original=reader.chains(**cfg,repeat=dict(query,hide=True))
    assert reader.verified27(original)==reader.verified27(base)
    now=reader.chains(**cfg,repeat=query)
    heard=now['round024']['sha256']
    assert heard!=start
    assert now['round024']['echo25']['comparison']['checks']['protected']
    voices=now['voicelines'][20]['echo25'][0]['state']
    assert voices['history']==history(base)[:20]
    assert voices['history']==history(now)[:20]
    voices['history'][2][0]*=-1
    refuse(lambda:echo25.verify(now,query),'history')
    refuse(lambda:reader.verified27(now),'verification')
    # A split bass before the last four events must make an old bit inert.
    split=dict(cfg,text='C3 D3 E3 F3 | E3 D3 C3 G2:54-53')
    arms={}
    for mode in ('full','cue-muted'):
        q=reader.chains(**split,repeat=dict(event=13,lag=8,state=mode))
        row,=q['round024']['echo25']['rows']
        assert row['reset']==7 and row['visible'] is None
        target=q['voicelines'][row['slot']]['echo25'][0]['state']
        xs=history(q)[:13]
        assert target['history']==xs and xs[7] is None
        assert m.score(xs,8,mode)==m.score(xs[8:],8,'full')
        arms[mode]=q['round024']['sha256']
    assert len(set(arms.values()))==1
    no=reader.chains(**cfg,repeat=dict(query,event=24))
    assert reader.verified27(no)==reader.verified27(base)
    assert no['round024']['echo25']['status']=='declined'
    fixed=reader.chains(**dict(cfg,seed=25130),repeat=dict(query,event=10))
    result=fixed['round024']['echo25']
    assert result['status']=='declined' and not result['comparison']['checks']['protected']
    assert result['comparison']['source']==sha256(reader.verified27(fixed)).hexdigest()
    expected={'none':start,'hidden':start,'full':heard,'recent':start,'timing':start,
              'prior-muted':start,'cue-muted':heard}
    def call(mode):
        if mode=='none':
            request=None
        elif mode=='hidden':
            request=dict(query,hide=True)
        else:
            request=dict(query,state=mode)
        p=reader.chains(**cfg,repeat=request)
        assert echo25._active.get() is None
        return sha256(reader.verified27(p)).hexdigest()
    modes=list(expected)*2
    with ThreadPoolExecutor(max_workers=3) as pool:
        assert list(pool.map(call,modes))==[expected[k] for k in modes]
    assert orig is play.perform
    audit=dict(player=player.name,requests_rejected=len(bad)+2,corruption_rejected=2,reset=arms,
               concurrency=len(modes),expected=expected,append='declined',ending_blocked=result['comparison'])
    (HERE/'guards.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(player.name,'OK')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

"""Adversarial and interrupted-return controls. Run in a fresh process."""
from copy import deepcopy
import json
from echo_panel import HERE,boot,config,hook,trial,echo25


def refuses(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Unexpected admission')


def enter(cfg):
    with echo25.policy(cfg):
        pass


def tests():
    import reader
    bad=[{},False,dict(trace=False),dict(trace=1),dict(trace=True,lag=8),
         dict(event=7,lag=8),dict(event=16,lag=8.0),dict(event=True,lag=8),
         dict(event=11,lag=8,hide=1),dict(event=17,lag=9),dict(event=11,lag=8,unknown='x')]
    for cfg in bad:
        refuses(enter,cfg)
    visible=dict(event=11,lag=8)
    hidden=dict(visible,hide=True)
    cfg=config('steps',25133)
    base,b=trial(cfg,None)
    assert base
    with hook():
        try:
            with echo25.policy(visible):
                with echo25.policy(None):
                    assert not echo25._active.get()
                assert echo25._active.get()['event']==11
                raise InterruptedError('Test')
        except InterruptedError:
            assert not echo25._active.get()
        q=reader.chains(**cfg)
        assert reader.verified24(q)==reader.verified24(base) and q['voicelines']==base['voicelines']
        off,sham=trial(cfg,None)
        assert sham==b and off['fingering']==base['fingering']
        h,control=trial(cfg,hidden)
        p,offer=trial(cfg,visible)
        assert control['sha256']==b['sha256']!=offer['sha256']
        assert offer['echo']['rows'][0]['target']==1 and control['echo']['rows'][0]['target']==0
        a,b=[x['voicelines'][11]['echo25'][0] for x in (h,p)]
        for key in ('recent','observed','source_event','slot','position'):
            assert a[key]==b[key]
        assert a['prediction']['old'] is None and b['prediction']['old']==1
        assert a['tilt']==[0,0,0] and b['tilt'][1]<0<b['tilt'][2]
        json.dumps(offer,allow_nan=False)
        def tamper(kind):
            modified=deepcopy(p)
            r=modified['voicelines'][11]['echo25'][0]
            if kind=='old':
                r['observed']['flag']^=1
            elif kind=='cue':
                r['source_event']+=1
            elif kind=='recent':
                r['recent'][1]['flag']^=1
            elif kind=='midi':
                n=next(n for n in modified['actions'] if n['event']==3 and n['hand']=='R')
                n['on']+=1/960
            elif kind=='clock':
                modified['trajectory'][10]['mpb']+=1
            elif kind=='omitted':
                modified['round024']['omit']=[11]
            elif kind=='identity':
                modified['structure'][3]['local']=4
            elif kind=='amount':
                r['tilt'][2]+=.01
            return echo25.verify(modified,visible)
        mutations=['old','cue','recent','midi','clock','omitted','identity','amount']
        for kind in mutations:
            refuses(tamper,kind)
        refuses(echo25.verify,p,hidden)
        refuses(echo25.verify,p,None)
        refuses(echo25.verify,p,dict(event=25,lag=8))
        # Current and later taps cannot supply the older cue or recent flags.
        future=deepcopy(p)
        n=next(n for n in future['actions'] if n['event']==12 and n['hand']=='R')
        n['on']+=1/960
        assert echo25.verify(future,visible)==offer['echo']
        refuses(reader.verified24,future)  # Full evidence still covers the suffix.
        clauses=[
            ('light',dict(light=[3]),11),
            ('omit',dict(rh_options=dict(omit=[11])),11),
            ('off',dict(florid=0),11),
            ('finish',{},24),
            ('closing',{},22),
            ('single',dict(passes=1,text=cfg['text']+' | '+cfg['text']),11),
            ('not_cycle',dict(text=cfg['text']+' E3'),11),
            ('length',dict(text=cfg['text'].replace('F3','F3*1.5')),11),
            ('split',dict(text=cfg['text'].replace('F3','F3:53-53')),11),
        ]
        checks={}
        for name,overrides,event in clauses:
            test=dict(cfg,**overrides)
            free,_=trial(test,None)
            target,result=trial(test,dict(event=event,lag=8))
            assert free and target,(name,result)
            assert result['echo']['status']=='declined',name
            assert reader.verified24(free)==reader.verified24(target),name
            assert free['fingering']==target['fingering'],name
            checks[name]=result['sha256']
        return dict(invalid_requests=len(bad),tamper_rejected=mutations,interruption_reset=True,
                    earlier_evidence_independent_of_later_tap=True,hidden=control,visible=offer,
                    blocked_identical_to_baseline=checks)


def strict():
    import reader,play
    report=json.loads((HERE/'echo_results.json').read_bytes())
    before=play.perform
    attempts=[]
    for item in report['attempts']:
        cfg=config(item['case'],item['seed'])
        base,baseline=trial(cfg,None)
        with hook():
            for t in item['trials']:
                req=dict(event=t['event'],lag=t['lag'])
                with echo25.matched(base):
                    q,r=trial(cfg,req)
                assert play.perform is before and q
                result=echo25.compare(base,q,req)
                target=t.get('locked_control',t)
                assert result['candidate']==r['sha256']==target['visible']['sha256']
                assert result['source']==baseline['sha256']==target['hidden']['sha256']
                assert result['passed']==all(target['comparison'][k] for k in (
                    'left','left_fingers','fingers','clock','tempo','complete_prior',
                    'prefix','before','omit','registration','bass','seed'))
                attempts.append(dict(case=item['case'],seed=cfg['seed'],request=req,**result))
                if cfg['seed']==25133:
                    loose,_=trial(cfg,req)
                    assert not echo25.compare(base,loose,req)['checks']['clock']
                    assert result['passed'] and result['changed']
                    interrupted=False
                    try:
                        with echo25.matched(base):
                            raise InterruptedError('Stop')
                    except InterruptedError:
                        interrupted=play.perform is before
                    assert interrupted
                    periods=[t['mpb'] for t in base['trajectory']]
                    with echo25.matched(base):
                        refuses(lambda: play.perform(clock33=periods[:-1]))
                    assert play.perform is before
                    altered=deepcopy(q)
                    altered['fingering']['assignments'][0]['finger']=0
                    assert not echo25.compare(base,altered,req)['passed']
                if cfg['seed']==25151 and t['event']==16:
                    assert not result['passed'] and not result['checks']['prefix']
    return attempts


if __name__=='__main__':
    boot()
    results=tests()
    results['strict']=strict()
    (HERE/'echo_checks.json').write_text(json.dumps(results,indent=1)+'\n')
    print('Passed echo controls',len(results['blocked_identical_to_baseline']))

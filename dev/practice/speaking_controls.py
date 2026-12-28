"""Paired checks on the actual practice bridge. Report gaps using R116 lifetimes.

CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 .venv/bin/python -IB dev/practice/speaking_controls.py
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_audit import cases as exercises, LOCAL, capture, load, measure, request, STUDY
from passage_controls import cases
from passage_joins import issue, stream


def ring(right,a,b):
    """Union of retained key life until release. No room tail, bass or masking."""
    from r117 import renew117
    durations=renew117.levels()
    gaps=[]
    t=a
    for n in sorted(right,key=lambda x:x['on']):
        start=n['on']
        end=min(n['off'],start+durations[n['m']]/1000)
        if end<=a or start>=b:continue
        if start>t:gaps.append(start-t)
        t=max(end,t)
    if t<b:gaps.append(b-t)
    return dict(below=round(sum(gaps),4),longest=round(max(gaps,default=0),4))


def observe(api,spec,focus):
    t=capture(api,spec)
    assert t['played']==spec['seed']
    first,end=focus
    start,stop=t['bass'][first],t['bass'][end]
    right=[x for x in t['contacts'] if x['hand']=='R']
    left=[[x['m'],x['tick']] for x in t['contacts'] if x['hand']=='L' and start<=x['on']<stop]
    w=measure(right,start,stop)
    return dict(midi=t['sha256'],checks=t['verified'],left=left,figures=t['figures'],
                attacks=w['attacks'],steps=w['stepNotes'],longestWait=w['longestAttackGap'],
                seconds=w['seconds'],ring=None if spec['instrument']=='organ' else ring(right,start,stop))


def main():
    assert __debug__ and os.getenv('CONTINUONET_SPEAK') in ('1','2')
    api,info=load(None)
    report=dict(**info,policy=sha256((STUDY/'speaking.py').read_bytes()).hexdigest(),
                pairs={},masks={},stream=[])
    tests=list(cases())
    tests[next(i for i,x in enumerate(tests) if x['name']=='sparse')]['exact']=False
    for name,(spec,n) in exercises().items():
        for seed in (71111,71107,71128):
            for amount in (.25,.5,.75,1):
                tests.append(dict(name=f'{name}-{seed}-{amount}',spec=dict(spec,florid=amount,seed=seed),
                                  focus=(0,n) if name=='pedal' else (3,4),exact=False))
    for case in tests:
        key=case['name']
        with patch.dict(api,{'_speak_read':api['_passage_read']}):
            before=observe(api,case['spec'],case['focus'])
        after=observe(api,case['spec'],case['focus'])
        same=before['midi']==after['midi']
        assert not case['exact'] or same,key
        assert before['left']==after['left'],key
        print(key,before['attacks'],after['attacks'],after['steps'],after['ring'],flush=True)
        report['pairs'][key]=dict(**case,baseline=before,trial=after,same=same)
    base=dict(request(),seed=71111,closing='key')
    for label,extra in dict(light=dict(light=[1]),hands=dict(hands=[[1,0,1,'bare']]),
                        silent=dict(silent=[1]),off=dict(florid=0),viol=dict(instrument='viol')).items():
        spec=dict(base,**extra)
        with patch.dict(api,{'_speak_read':api['_passage_read']}):
            normal=issue(api,spec)
        trial=issue(api,spec)
        assert normal==trial,label
        a,b=trial['bass'][1:3]
        if label in ('silent','hands'):
            assert [m for m,on,off,_ in trial['notes'] if on<b-.01 and off>a+.01]==(
                [] if label=='silent' else [50])
        if label=='viol':assert trial['trace']['grips']
        report['masks'][label]=trial['sha256']
    stream(api,base,report)
    if 'written_pedal' in api:
        # The browser supplies the instrument. A direct reader request can
        # use the default, including when the written pedal has a light mask.
        spec=dict(base,text='D3*4 | D3*4 | D3:64-53*4 | D3:64-53*4 | A2:#3*4 | D3*4')
        del spec['instrument']
        report['defaultInstrument']=issue(api,spec)['sha256']
    dest=LOCAL/('speaking-controls-'+info['session'][:12]+'.json')
    dest.write_text(json.dumps(report,indent=1)+'\n')
    print(dest,len(tests),'pairs',report['verified'],'stream contacts',report['distinctPasses'],'distinct')


if __name__=='__main__':main()

"""Reproduce both playing modes and keep the earlier keyboard report separate."""
import argparse
from copy import deepcopy
import gzip
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inside_catalog import FLAGS,OUT as CACHE
LOCAL=CACHE.parents[1]

def mount(mode):
    for k,v in dict(FLAGS,INSIDE=1,SECOND=mode).items():
        os.environ['CONTINUONET_'+k]=str(v)
    import form_test, preview
    files,meta=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=form_test.bridge('viol')
    assert preview.REALLOCATE==(mode=='1')
    assert meta['checkpoint'].startswith('4f134d4cd3f6')
    return api,meta['session']

def deadline(sp,policy,first,last,b,u,n,d):
    # Force both hand decisions through the same native projection. Supply a
    # clock at the feasibility boundary rather than ask the reader for it.
    c=dict(key='C',text=f'{first}:53*1 {last}*0.125',meter=4,passes=1,style='air',florid=1,silent=[])
    source=dict(seed=1,notes=[[b,0,1,0],[u,0,1,0],[n,1,1+d,0]],bass=[0.,1.],length=1+d,sha256='fixture')
    try:
        sp.project(c,deepcopy(source),'viol',{},bow_rhythm=True)
    except ValueError as exc:
        assert str(exc)=='Viol: insufficient time for string or hand change'
    else:
        raise AssertionError('The fixture must actually fail first')
    r=deepcopy(source)
    sp.project(c,r,'viol',{},bow_rhythm=True,second=policy)
    x,y=r['trace']['grips']
    assert x['second']['action']=='change courses' and [m for m,*_ in r['notes']]==[b,u,n]
    assert sp.pitches('viol',x['second']['original'])==x['pitches']
    assert len(y['shape'])==1 and r['notes'][2][2]-r['notes'][2][1]>.010
    return dict(grip=x['pitches'],before=x['second']['original'],after=x['shape'],
                nextPitch=n,seconds=d,nextContact=r['notes'][2][2]-r['notes'][2][1])

def verify(mode):
    api,pin=mount(mode)
    sp,sc=api['string_player'],api['second_course']
    policy=sc.guard if mode=='guard' else sc.project
    resolver=api['inside_return'].refine
    deadlines=[deadline(sp,policy,*args) for args in (
        ('B3','G2',59,62,43,.0625),('A3','F#2',57,64,42,1/12))]
    # An isolated crossing with the only supporting key released at 30 ms.
    cfg=dict(key='C',text='D2:53*1',meter=4,passes=1,style='air',florid=1,silent=[])
    prior=dict(shape=[[1,0]],elapsed=.6,viol=sp.viol_gesture.play(((1,0),),0,.6,connected=True)[2])
    def crossing(release,active):
        r=dict(seed=1,notes=[[38,0,.88,0],[57,0,release,0]],bass=[0.],length=.9,sha256='fixture')
        sp.project(cfg,r,'viol',prior,bow_rhythm=True,second=active)
        return r['trace']['grips'][0]
    assert crossing(.030,None)['pitches']==[38,45]
    assert crossing(.030,policy)['pitches']==[38]
    assert crossing(.4,policy)['pitches']==[38,45]
    keyboard=[]
    for amount in (0,25,50,75,100):
        a=json.loads((LOCAL/f'figure/8854/pedal-{amount}.json').read_text())
        r=json.loads(api['realize'](json.dumps(a['config'])))
        assert r['notes']==a['bridge']['notes'] and r['bass']==a['bridge']['bass']
        assert r['length']==a['bridge']['length'] and r['sha256']==a['bridge']['sha256']
        keyboard.append(dict(level=amount,sha256=r['sha256'],notes=len(r['notes'])))
    assert keyboard==json.loads((CACHE.parent/'keys.json').read_text())['identical']
    controls=[]; tested=changed=exits=0
    with gzip.open(CACHE/'trial.jsonl.gz') as stream:
        for item in map(json.loads,stream):
            c=item['spec']
            before=item['result']
            r=deepcopy(item['source'])
            sp.project(c,r,'viol',{},bow_rhythm=True,interior=resolver,second=policy)
            r=json.loads(json.dumps(r,allow_nan=False))
            diff=before['sha256']!=r['sha256']
            if item['mode']=='mask' or not c['florid']:
                assert not diff
            old=before['trace']['grips']; new=r['trace']['grips']
            assert len(old)==len(new)
            assert sum(len(g['shape']) for g in old)==sum(len(g['shape']) for g in new)
            for g,h in zip(old,new):
                assert g['shape'][0]==h['shape'][0] and g['pitches'][0]==h['pitches'][0]
                assert g.get('interior')==h.get('interior')
                assert g.get('echo')==h.get('echo')
                assert [s['direction'] for s in g['strokes']]==[s['direction'] for s in h['strokes']]
                if mode=='guard':
                    assert g['shape']==h['shape']
                exits+=int('upperExit' in h)
            tested+=1; changed+=int(diff)
            if (item['name'],c['seed']) in (('Barbara Strozzi, Lagrime mie',71102),('Loure',71128)):
                full=json.loads(api['realize'](json.dumps(c)))
                assert full['sha256']==r['sha256'] and full['notes']==r['notes']
                assert diff==(item['name']!='Loure' or mode=='1')
                controls.append(dict(name=item['name'],hash=r['sha256'],changed=diff))
    assert tested==230 and len(controls)==2 and exits==15
    path=LOCAL/f"second/check-{pin[:12]}.json"
    path.write_text(json.dumps(dict(session=pin,mode=mode,tested=tested,changed=changed,exits=exits,
                                    controls=controls,keyboard=keyboard,deadlines=deadlines),indent=2)+'\n')
    print(path, tested,changed,exits,controls)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['guard','1'])
    verify(cli.parse_args().mode)

"""Exercise the interior proposal directly, before the hand commits.

Run .venv/bin/python -IB dev/practice/inside_physics.py. The keyboard support
and timing fixtures are controlled inputs, not recordings or reader output.
"""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
STUDY=ROOT/'pretrain/instrument_practice'
PIN='4f134d4cd3f6'
sys.path[:0]=[str(HERE),str(STUDY),str(ROOT/f'local/round120/player-{PIN}')]
import figures
from hands import pitches
from interior_contact_test import EPS, near, validate_interior
from viol_gesture import play, rest

SHAPES={
    'D':('Dm','D2:53',((6,0),(5,2))),
    'E':('Em','E2:53',((6,2),(5,0))),
    'C':('C','C3:53',((4,0),(3,0))),
    'F':('F','F2:53',((6,3),(5,2))),
}
OUT=ROOT/'local/instrument_practice/inside/physics'


def prepare(shape='D',meter='4/4',written=4,seconds=4.,mode='normal',start=7.237):
    key,word,grip=SHAPES[shape]
    if mode=='single':
        grip=grip[:1]
    bar=float(Fraction(meter))*4
    slot=figures.read(f'{word}*{written}',key,bar)['slots'][0]
    incoming=play(((1,4),),0.,.45,connected=True)[2] if mode=='crossing' else None
    lift=None
    if mode=='prior':
        unit=seconds/written
        lift=start+seconds-unit,start+seconds-.5*unit
    original=play(grip,start,seconds,incoming,connected=mode!='detached',strong=True,lift=lift)
    keys=pitches('viol',grip)
    assert keys[0]==slot.b and all(k%12 in slot.pcs for k in keys)
    source=[[m+12,start,start+seconds,0] for m in keys]
    if mode=='crossing':
        assert original[1]['delay_s']>0
    return original,incoming,dict(slot=slot,meter=meter,start=start,span=seconds,
                                  source=source,amount=1.,style='air',event=slot.event)


def probe(refine,prepared,seed,*,amount=1.,source=None):
    plain,incoming,params=prepared
    args=dict(params,seed=seed,amount=amount)
    if source is not None:
        args['source']=source
    candidate=refine(*deepcopy(plain),**deepcopy(args))
    group,info,hand=candidate
    result=dict(seed=seed,turns=len(plain[1]['strokes'])-1,prior=bool(plain[1]['division']),
                crossing=incoming is not None,accepted=False)
    assert info['division']==plain[1]['division']
    if len(hand['shape'])==1:
        assert candidate==plain
        return result
    added=validate_interior(plain,candidate,incoming=incoming,min_contact=.200,min_rest=.205)
    if not added:
        assert candidate==plain
        return result
    assert amount>0
    (leave,back),=added
    assert back-leave<=.360+EPS
    assert leave-args['start']+EPS>=args['span']/5
    assert leave-info['strokes'][0]['on']+EPS>=args['span']/5
    near(info['interior']['leave'],leave)
    near(info['interior']['back'],back)
    lower,upper=pitches('viol',hand['shape'])
    restored,=[n for n in group if n[0]==upper and abs(n[1]-back)<EPS]
    bass,=[n for n in group if n[0]==lower and n[1]<leave<back<n[2]]
    before,=[n for n in group if n[0]==upper and abs(n[2]-leave)<EPS]
    assert before[3] | 64 == restored[3]
    assert upper%12 in args['slot'].pcs
    shared_end=min(restored[2],bass[2])
    overlap=max((min(b,shared_end)-back for k,a,b,_ in args['source']
                 if k%12==upper%12 and a<=back+1e-9),default=0.)
    assert overlap>=.030-EPS, 'No support at the actual restored double contact'
    # The learned decision is the re-entry in sixteenths. Only its
    # position must lie on the grid. The lift itself is a physical gap.
    tick=(back-args['start'])*args['slot'].d*4/args['span']
    near(tick,round(tick))
    assert 0<tick<=args['slot'].d*4-4+EPS
    assert round(tick+args['slot'].beat*4)%int(Fraction(args['meter'])*16)
    # A later hand sees the exact same frame, remaining hair and idle
    # time even after a local-clock reset and an intervening silence.
    for pause in (0.,.18):
        resumed=rest(json.loads(json.dumps(hand,allow_nan=False)),pause)
        normal=rest(plain[2],pause)
        assert play(((2,4),),0.,.62,resumed)==play(((2,4),),0.,.62,normal)
    result.update(accepted=True,leave=leave,back=back,gap=back-leave,
                  before=leave-before[1],after=shared_end-back,overlap=overlap,
                  tick=round(tick),direction=bass[3]&1,open=bool(restored[3]&128))
    return result


def boundaries(run):
    """Give the callback exactly one supported grid point at a time."""
    normal=prepare(written=8,seconds=8.)
    crossing=prepare(written=8,seconds=8.,mode='crossing')
    params=normal[2]
    start=params['start']
    base,upper=params['source']
    tests={}

    def check(name,case,tick,expect,begin=0.,end=.031):
        host=case[2]
        back=host['start']+host['span']*tick/(4*host['slot'].d)
        source=[host['source'][0],[upper[0],back+begin,back+end,0]]
        result=probe(run,case,71111,source=source)
        assert result['accepted']==expect, name
        if expect:near(result['back'],back)
        tests[name]=result

    check('support31ms',normal,10,True)
    check('support29ms',normal,10,False,end=.029)
    check('alreadyReleased',normal,10,False,begin=-.090,end=0.)
    check('arrivesLate',normal,10,False,begin=.001,end=.09)
    # An incoming crossing moves the reversal to 2.390 s. The tenth
    # sixteenth spans it, the eleventh leaves too little restored contact
    # before the new lift, and the twelfth clears both conditions.
    for tick,name in ((11,'crossing'),(10,'reversal')):
        check(name+'Free',normal,tick,True)
        check(name+'Busy',crossing,tick,False)
    check('crossingClear',crossing,12,True)
    check('finalQuarter',normal,30,False)
    check('downbeat',normal,16,False)
    for ms in (199,201):
        prior=play(SHAPES['D'][2],start,8.,connected=True,strong=True,
                   lift=(start+2.5+ms/1000,start+3.1))
        assert prior[1]['division']
        check('priorGap'+str(ms),(prior,None,params),10,ms==201)
    # With five quarters and a one-sixteenth lift, rejoining on tick 5
    # means the upper contact leaves exactly one fifth into the span.
    fifth=prepare(written=5,seconds=5.)
    for t in (4,5,6):
        check('opening'+str(t),fifth,t,t>=5)
    delayed=prepare(written=5,seconds=5.,mode='crossing')
    check('openingDelayed',delayed,5,False)
    check('openingDelayedReady',delayed,6,True)
    for duration in (5.1,6.):
        for origin in (0.,7.237,60.,120.):
            host=prepare(written=5,seconds=duration,start=origin)
            # Give support 10 ms early to isolate only the initial fifth.
            check(f'clock-{duration}-{origin}',host,5,True,begin=-.01,end=.08)
    return tests


def main():
    assert __debug__
    import inside_return
    run=inside_return.refine
    rows=[]
    # Compare equal written lengths at different speeds, and equal
    # elapsed spans in simple and compound meters. Always retain refusals.
    modes=('normal','crossing','prior','detached')
    for shape,meter,bars,seconds,mode in product(SHAPES,('4/4','6/8'),(1,2,4),
                                                (2.,4.04,8.,16.),modes):
        written=bars*(4 if meter=='4/4' else 3)
        case=prepare(shape,meter,written,seconds,mode)
        for seed in (71111,71128):
            try:
                row=probe(run,case,seed)
            except Exception:
                print('Failed case',shape,meter,written,seconds,mode,seed)
                raise
            rows.append(dict(shape=shape,meter=meter,written=written,seconds=seconds,mode=mode,**row))

    controls=Counter()
    for mode,options in [('single',dict(mode='single')),('off',{}),('small',dict(seconds=.15)),
                         ('unsupported',dict(meter='5/4',written=5)),('noUpper',{}),
                         ('duringTurn',dict(seconds=8.))]:
        case=prepare(**options)
        extra={}
        if mode=='off':
            extra['amount']=0
        if mode=='noUpper':
            extra['source']=case[2]['source'][:1]
        if mode=='duringTurn':
            strokes=case[0][1]['strokes']
            assert len(strokes)>1
            upper=case[2]['source'][1][0]
            extra['source']=[case[2]['source'][0],[upper,strokes[0]['off'],strokes[1]['on'],0]]
        for seed in range(71111,71119):
            assert not probe(run,case,seed,**extra)['accepted'], (mode,seed)
            controls[mode]+=1
    edges=boundaries(run)
    accepted=[r for r in rows if r['accepted']]
    metrics=dict(total=len(rows),accepted=len(accepted),controls=dict(controls),boundaryTests=len(edges),
                 prior=sum(r['prior'] for r in rows),
                 turns=sum(r['turns'] for r in rows),
                 byMeter=dict(Counter(r['meter'] for r in accepted)),
                 byMode=dict(Counter(r['mode'] for r in accepted)),
                 onOpen=sum(r['open'] for r in accepted),onReverse=sum(r['direction'] for r in accepted),
                 withTurn=sum(bool(r['turns']) for r in accepted),
                 withPrior=sum(r['prior'] for r in accepted),
                 minima={k:min((r[k] for r in accepted),default=None) for k in ('before','gap','after','overlap')})
    print(metrics)
    pins={p:sha256((STUDY/p).read_bytes()).hexdigest()
          for p in ('inside_return.py','inside_weights.json','viol_gesture.py')}
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/('probes-'+pins['inside_return.py'][:12]+'.json')
    path.write_text(json.dumps(dict(metrics=metrics,pins=pins,rows=rows,edges=edges),allow_nan=False)+'\n')
    print(path)
    assert len(metrics['byMeter'])==2 and metrics['withTurn'] and metrics['byMode'].get('crossing')


if __name__=='__main__':main()

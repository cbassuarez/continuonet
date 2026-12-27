"""Paired key-down evidence. Report comparisons in milliseconds at captured tempo."""
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s

AUDIT='4d9ac1f0ba6eae5acc19ef08e9d3097fba2465bddb57c3dd8e1202754378d2af'


def tests():
    # A tempo change, two root attacks, a disappearing bass and a clipped gap.
    clock=s.clock([[0,960000],[200,480000]])
    assert clock(300)-clock(100)==150*s.MS
    assert s.spans(21,21,[(0,300)])==[]
    assert s.spans(0,300,[(0,200)],[(200,240)])==[]
    def notes(p,track=2):
        return {36:[(0,140)],60:[(0,125),(200,400)],64:[(0,260)],67:[(0,300)]}[p]
    z=s.side(clock,0,300,notes,(200,400),36,dict(root=60,third=64,sixth=67))
    assert z['joint']['strict']==0 and z['joint']['pitch']==125 and z['joint']['upper']==30
    assert z['line']['root']['gaps']==[75] and z['line']['held']['total']==50
    assert s.alone(clock,0,200,300,(170,240),[(0,150),(250,300)])['total']==50
    assert s.alone(clock,0,200,300,(170,240),[(180,220)])['total']==0
    assert s.alone(clock,0,200,300,(170,240),[(0,198),(200,202)])['total']==2


def stats(xs):
    a=sorted(xs)
    return [round(x,4) for x in (a[0],a[ceil(.05*len(a))-1],median(a),a[ceil(.95*len(a))-1],a[-1])]


def side(items,part):
    spans=[r['sides'][part] for r in items]
    result={}
    for name in ('held','root','third','sixth','bass'):
        v=[r['line'][name] for r in spans]
        result[name]=dict(fraction=stats(a['fraction'] for a in v),
            longest=stats(a['longest'] for a in v),
            below_fifth=sum(a['fraction']<.2 for a in v),
            continuous_below_fifth=sum(a['longest']<x['width']/5 for a,x in zip(v,spans,strict=True)),
            full=sum(a['fraction']==1 for a in v),
            interrupted=sum(bool(a['gaps']) for a in v),
            maximum_inner_gap=round(max([0]+[x for a in v for x in a['gaps']]),4))
    together={}
    for field in sorted(spans[0]['joint']):
        ms=[x['joint'][field] for x in spans]
        together[field]=dict(longest=stats(ms),zero=ms.count(0),at_least_80=sum(x>=80 for x in ms))
    return dict(lines=result,joint=together)


def summary(items):
    def joint(r,k):
        return min(part['joint'][k] for part in r['sides'].values())
    def status(rows):
        return dict(n=len(rows),strict80=sum(joint(r,'strict')>=80 for r in rows),
                    zero_strict=sum(joint(r,'strict')==0 for r in rows),
                    any_root80=sum(joint(r,'pitch')>=80 for r in rows),
                    zero_ordinary_pitch=sum(joint(r,'pitch')==0 for r in rows),
                    isolated_over_80=sum(r['isolated_all']['total']>80 for r in rows))
    def motion(name):
        line=[r['motion'][name] for r in items]
        gaps=[r['signed_gap'] for r in line]
        via=[r['via_max_gap'] for r in line if r['via_max_gap'] is not None]
        return dict(gap=stats(gaps),zero=gaps.count(0),above200=sum(g>200 for g in gaps),
                    release=stats(r['release'] for r in line),attack=stats(r['attack'] for r in line),
                    shapes=Counter(r['shape'] for r in line),via=len(via),
                    via_max_gap=stats(via) if via else None)
    def short(r):
        a,b=(r['sides'][p] for p in ('approach','arrival'))
        return dict(index=r['index'],slot=r['slot'],keyboard=r['keyboard'],root_shape=r['root_shape'],
                    strict=round(a['joint']['strict'],3),early=round(r['early'],3),
                    arrival=round(b['joint']['strict'],3),alone=round(r['isolated_all']['total'],3))
    weak=[r for r in items if joint(r,'strict')<80]
    group={key:{name:status([r for r in items if r[key]==name])
                for name in sorted(set(r[key] for r in items))}
           for key in ('mode','keyboard','role','root_shape','degree')}
    return dict(capture=s.PIN,local_sha256=s.digest((s.OUT/'joins.json').read_bytes()),
                summary_order=['minimum','p05','median','p95','maximum'],overall=status(items),
                transfers=sum('transfer' in r['anchor'] for r in items),
                held_entire_pair=sum(all(a['line']['held']['fraction']==1 for a in r['sides'].values())
                                     for r in items),
                motion={k:motion(k) for k in ('third','sixth')},
                isolated_ms={key:stats(r[key]['total'] for r in items)
                             for key in ('isolated_upper','isolated_all')},
                sensitivity={key:{str(ms):sum(joint(r,key)>=ms for r in items)
                                   for ms in (20,40,60,80,100,120,150)} for key in ('strict','pitch')},
                by_side={k:side(items,k) for k in ('approach','arrival')},
                by_group=group,early80_of_weak=sum(r['early']>=80 for r in weak),
                short=[short(r) for r in weak])


def verify(items):
    # Compare every tied-contact overlap with the independent R043 audit,
    # including the 25 joins under its 80 ms test. No borrowed verdicts.
    audited=s.load(s.ROOT/'local/round043/transfer/player-5e8929a885f9-inspect.json',AUDIT)
    by_id={(r['index'],j['slot']):j for r in audited for j in r['joins']}
    for r in items:
        prev=by_id.pop((r['index'],r['slot']))
        assert r['anchor']==prev['held']
        for key,ms in zip(('approach','arrival'),prev['overlap'],strict=True):
            assert abs(r['sides'][key]['joint']['strict']-ms)<1e-6
    assert not by_id


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    tests()
    report=s.read()
    assert json.loads((s.OUT/'joins.json').read_bytes())==json.loads(json.dumps(report))
    verify(report)
    summary_rows=summary(report)
    (s.HERE/'results.json').write_text(json.dumps(summary_rows,indent=1,allow_nan=False)+'\n')
    print('All 480 sides verified',summary_rows['overall'])

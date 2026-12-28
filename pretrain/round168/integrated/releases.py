"""Specify which boundary contacts and written roles actually changed."""
from collections import Counter
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from compare import read,clock,note_windows


def detail(a,b):
    ma,mb=clock(a),clock(b)
    left=lambda z:[q for q in z['hand']if q[3]!=2]
    bound=lambda z:Counter((tick,m)for tick,m,start,end,f in z['holds'])
    bound_end=lambda z:Counter((tick,m,end)for tick,m,start,end,f in z['holds'])
    before=bound(a);after=bound(b)
    protected=[]
    for x,y in zip(a['slots'],b['slots'],strict=True):
        if x['event']!=a['target']:continue
        vals=[note_windows(q,s,m)for q,s,m in ((a,x,ma),(b,y,mb))]
        if vals[0]!=vals[1]:protected.append(vals)
    def hands(d):return {(x,m,h):(u,f)for x,u,m,h,f in d['hand']}
    old,new=hands(a),hands(b)
    durations=[]
    for t,m,h in sorted(old.keys()&new.keys()):
        x,f=old[t,m,h];y,g=new[t,m,h]
        if x==y:continue
        change=(mb(y)-mb(t))-(ma(x)-ma(t))
        durations.append([t,m,h,x,y,round(change,4)])
    return dict(id=a['id'],seed=a['seed'],leftTicksAndFingers=left(a)==left(b),
        sameClock=a['tempo']==b['tempo'],sameExit=a['last']==b['last'],samePromised=a['owed']==b['owed'],
        literalChanged=protected,releaseShifts=durations,lost=list((before-after).elements()),
        gained=list((after-before).elements()),pastReleases=bound_end(a)==bound_end(b),
        totalAdded=len(new.keys()-old.keys()),totalRemoved=len(old.keys()-new.keys()))


def summary(panel):
    earlier,later=read(panel,'167'),read(panel,'172')
    rows=[detail(a,b)for a,b in zip(earlier,later,strict=True)if 'midi'in a and 'midi'in b and a['audible']!=b['audible']]
    def tests(k):return [q['id']for q in rows if not q[k]]
    return dict(changed=len(rows),leftTicksOrFingers=tests('leftTicksAndFingers'),
        tempo=tests('sameClock'),exit=tests('sameExit'),promise=tests('samePromised'),
        boundaryReleases=tests('pastReleases'),
        lost=sum(len(q['lost'])for q in rows),gained=sum(len(q['gained'])for q in rows),
        attackAdds=sum(q['totalAdded']for q in rows),attackRemovals=sum(q['totalRemoved']for q in rows),
        changes=rows if panel in ('controls','matched')else None)


def matched():
    out={}
    for v in ('167','172'):
        a={row['id'][:-3]:row for row in read('controls',v)if row['id'].endswith('-53')}
        b={row['id'][:-3]:row for row in read('matched',v)}
        assert a.keys()==b.keys()and len(a)==16
        pairs={}
        for name,u in a.items():
            w=b[name]
            assert u['accepted']==w['accepted']
            assert u['route']==w['route']
            active=[]
            for d in [u,w]:
                s=next(slot for slot in d['slots']if slot['event']==d['target'])
                active.append(note_windows(d,s,clock(d)))
            five,six=active
            assert five['fifthInGrip'] and not five['sixthInGrip'] and five['fifth']>0
            assert six['sixthInGrip'] and not six['fifthInGrip'] and six['sixth']>0
            pairs[name]=dict(seed=u['seed'],heardFive=five['fifth'],sixthWithoutFifthIn53=five['sixthOnly'],
                             heardSix=six['sixth'],fifthWithoutSixthIn6=six['fifthOnly'])
        out[v]=pairs
    return out

if __name__=='__main__':
    panels=sys.argv[1:]or ('fresh','controls','matched','dev','holds','mixed')
    out={p:summary(p)for p in panels}
    out['sameSeed']=matched()
    (D/'releases.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
    print('Verified',len(out['sameSeed']['172']),'matched controls each',list(panels))

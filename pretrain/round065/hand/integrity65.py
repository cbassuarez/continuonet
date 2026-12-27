"""Test the reader's own entry checks on valid and corrupted performance records."""
from collections import Counter
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture65 import pan,get,earlier,cells
from motion.audit import clock,start

def run():
    spec=earlier.init('065')
    from r065 import entry65
    from r062 import motion62
    checks=Counter()
    for k in ['ordinary','fresh','new','draw1','draw2','draw3','draw4']:
        for r in get('065',k):
            roll=r['trace'].get('roll')
            if not roll:continue
            prior=[];measured=[]
            ns=pan.keys(r['rows']);ms=clock(r)
            arm=r['arm']
            for s,f in cells(r):
                t=f['times'][0];item=f['entry65']
                def check(q,notes=ns):
                    entry65.check(int(arm),s['event'],q,notes,s,prior,measured,ms)
                    actual=[(a,m)for a,b,m,h in notes if h==2 and a in q['times']]
                    motion62.check(q,actual,measured.copy())
                check(f)
                def rejects(label,q,notes=ns):
                    try:check(q,notes)
                    except ValueError:checks[label]+=1
                    else:raise AssertionError((k,r['i'],arm,label))
                if item:
                    rejects('wrong probability',dict(f,entry65=dict(item,join=0.)))
                    rejects('wrong history',dict(f,entry65=dict(item,sizes='0')))
                    rejects('wrong draw',dict(f,entry65=dict(item,draw=1.)))
                    rejects('unannounced',dict(f,entry65=None))
                    rejects('no lower attack',f,[v for v in ns if not(v[0]==start(s)and v[3]==0)])
                    extra=[x for a,x in f['extra62']if a==t]
                    if extra:
                        rejects('unheard partner',f,[v for v in ns if not(v[0]==t and v[2]==extra[0]and v[3]==2)])
                        rejects('false trial',dict(f,entry65=dict(item,tries=0)))
                        rejects('blocked finger',dict(f,limit65=[(s['event'],1)]))
                        altered=[(a,a+1 if a==t and m==extra[0]and h==2 else u,m,h)for a,u,m,h in ns]
                        rejects('short chord',f,altered)
                prior.extend(zip(f['times'],f['pitches'],strict=True))
                for a in f['times']:measured.append(sorted(m for u,b,m,h in ns if u==a and h==2))
    prior={x['arm']:x for x in get('064','draw3')}['653406']
    fixed={x['arm']:x for x in get('065','draw3')}['653406']
    assert prior['raw']==fixed['raw'] and fixed['trace']['roll']['limit65']==[[1,1]]
    assert not json.loads((D/'draw3.json').read_bytes())['problems']
    assert json.loads((D/'first/draw3.json').read_bytes())['problems'][0][:2]==['6-653406','lost roll']
    assert len(checks)==9 and min(checks.values())>=40
    out=dict(archive=spec['after_sha256'],failed=checks,protected=dict(name='6-653406',midi=fixed['raw'],
            limits=fixed['trace']['roll']['limit65'],prior=prior['prior'],attempts=fixed['trace']['attempts']))
    (D/'integrity.json').write_text(json.dumps(out,indent=1)+'\n')
    print(checks)
if __name__=='__main__':run()

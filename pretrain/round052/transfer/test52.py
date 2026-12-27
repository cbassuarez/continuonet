"""Independent assessment of observed timing and exact protected contacts on ordinary calls."""
from pathlib import Path
import csv,sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from count52 import HERE,DATA,LOCAL,BASE,ZIP,records,audit,observed,evidence,count_all,fp,sha,encode,jobs
import numpy as np
SOURCE='072affbed02afe8470b579edefbd05356dc200043bbca11d4c6b0350f4141df2'
ATOMS=json.loads((LOCAL/BASE/'r049/gaps49.json').read_bytes())['atoms']


def draw(seed,k):
    u=float(np.random.default_rng([seed,k,49051]).random())
    v=u
    for i,(w,width,s) in enumerate(ATOMS):
        v-=w
        if v<0 or i==len(ATOMS)-1:
            return dict(cell=i,draw=u,width=width,ratio=s,gaps=[1000*width*r for r in (s,1-s)])


def active(p,d):
    def bit(lo,hi,bass):
        duration=audit.length(p['tempo'],lo,hi)
        return int(any(r['track']==2 and lo<=r['tick']<hi and r['pitch']>=max(48,bass+4)
               and max(145,.2*duration)<=audit.length(p['tempo'],lo,r['tick'])<.8*duration for r in p['rows']))
    return [bit(*v) for v in d['bounds']]


def sites(p):
    if p["memory"].get("status")=="accepted":return []
    return [x['event'] for x in p['grouped'] if x['shape'] and x['shape'][0]=='up'
            and x['group'] and x['unblocked'] and x['duration']>=.45]


def delta(p,q,j,d,slot):
    before,after=[observed(x,d,slot) for x in (p,q)]
    choice=draw(j['cfg']['seed'],slot)
    details=dict(event=slot,before=before,after=after,expected=choice)
    if not (before and after):return details,dict(observed=False)
    lo,hi,bass=d['bounds'][slot]
    changed=set(before['keys'][1:])
    def contacts(piece):
        return sorted(encode(dict(n,tick=-1) if n['track']==2 and lo<=n['tick']<hi and n['pitch'] in changed else n) for n in piece['rows'])
    def actions(piece):
        return sorted(encode([i,m,None if h=='R' and i==slot and m in changed else t,u,h,k]) for i,m,t,u,h,k in piece['actual'])
    motion=[y-x for x,y in zip(before['offsets'],after['offsets'],strict=True)]
    mismatch=[abs(x-y) for x,y in zip(after['gaps'],choice['gaps'],strict=True)]
    details.update(max_ms=max(map(abs,motion)),error_ms=max(mismatch),shift_ms=motion,
              before_width=sum(before['gaps']),after_width=sum(after['gaps']))
    checks=dict(ascending=before['kind']==after['kind']=='up',keys=before['keys']==after['keys'],
        instrument=j['cfg']['instrument']=='harpsichord',first=motion[0]==0,
        group=slot in sites(p),contact=contacts(p)==contacts(q),actions=actions(p)==actions(q),
        release=after['offsets'][2]<=240 and after['overlap']>=32 and min(after['gaps'])>=8,
        meets_floor=max(map(abs,motion))>=35,
        fitted=max(mismatch)<=2 and abs(sum(after['gaps'])-sum(choice['gaps']))<=1.001,
        later=all(x==y for k,(x,y) in enumerate(zip(p['lines_sha'],q['lines_sha'],strict=True)) if k!=slot))
    return details,checks


def compare(i,j,d,p,q,control=None):
    result=dict(index=i,design=int(j['design']),degree=j['degree'],control=control,
           board=j['cfg']['instrument'],seed=j['cfg']['seed'],source=p.get('midi'),midi=q.get('midi'),
           old=p['status'],new=q['status'])
    if 'rows' not in p or 'rows' not in q:
        return dict(result,issues=['failure'],prior=p.get('reason'),after=q.get('reason'))
    old,marks,joins=evidence(p,j,d)
    new,marks1,joins1=evidence(q,j,d)
    changed=result['source']!=result['midi']
    ordinary=not control
    hosts=sites(p) if ordinary and result['board']=='harpsichord' else []
    checks=dict(status=p['status']==q['status'],registration=p['registration']==q['registration'],clock=q['tempo']==p['tempo'],
        marks=marks==marks1,joins=joins==joins1,protection=p['protected']==q['protected'] and p['omit']==q['omit'],
        bass=[x for x in p['rows'] if x['hand']=='L']==[x for x in q['rows'] if x['hand']=='L'],
        metadata=all(v==q['meta'][k] for k,v in p['meta'].items() if k!='voicelines'),
        memory=p['memory']==q['memory'],activity=active(p,d)==active(q,d),
        valid=bool(new['physical'] and new['judge'] and new['complete']==new['opportunities']))
    result.update(changed=changed,hosts=hosts,complete=new['complete'],support80=new['support80'])
    if ordinary:
        checks['log']=not q['log'] if not changed else bool(q['log'] and q['log']['mode']=='rise' and q['log'].get('automatic52') is True and
            q['log']['applied']==1 and q['log']['reference']==p['midi'] and q['log']['sha256']==q['midi'])
    if control:checks['manual']=not q['log'].get('automatic52')
    if not changed:
        checks['idle']=p['rows']==q['rows'] and p['ledger']==q['ledger'] and p['actual']==q['actual'] and p['lines_sha']==q['lines_sha']
    else:
        checks['ordinary']=ordinary
        def attacks(x,k):
            return sorted((m,a,b,h) for e,m,a,b,h,t in x['actual'] if k==e)
        altered=[k for k in range(len(p['grouped'])) if attacks(p,k)!=attacks(q,k)]
        checks['first_offer']=bool(hosts and altered==hosts[:1])
        result.update(moved=altered)
        if len(altered)==1:
            result['detail'],extra=delta(p,q,j,d,altered[0])
            checks.update(extra)
            if q['log']:
                observed_log=q['log']['change']
                checks['recorded']=observed_log['event']==altered[0] and all(
                     val==result['detail']['expected'][key] for key,val in observed_log['observed']['law'].items())
    result['issues']=[name for name,value in checks.items() if not value]
    return result


def held(pairs,src,new):
    # R052 gaps.py distribution and R048 energy score. Include every first offer
    # using the played original timing if it had to be declined.
    sys.path.insert(0,str(HERE.parents[1]/'round048/roll'))
    import learn
    examples=learn.prepare(learn.events(),True)
    members=[]
    panel=jobs()
    for r in pairs:
        if not r.get('hosts'):continue
        i=r['index']
        event=r['hosts'][0]
        entry=dict(index=i,design=r['design'],event=event,changed=r['changed'])
        for k,source in [('before',src),('actual',new)]:
            x=observed(source[i]['plain'],panel[i][2],event)
            assert x['kind']=='up'
            entry[k]=x['gaps']
        members.append(entry)
    assert members
    def energy(rows):
        scores={}
        for work in [4,5]:
            ref=[r for r in examples if r['work']==work]
            y=np.array([r['y'] for r in ref])
            w=learn.weights(ref)
            values=dict(rises=len(ref),players=len({r['player'] for r in ref}))
            for arm in ('before','actual'):
                distribution=[]
                for r in rows:
                    a,b=r[arm]
                    distribution.append([1/len(rows),(a+b)/1000,a/(a+b)])
                values[arm]=learn.dist(y,w,np.array(distribution))['gaps_ms']
            values['difference']=values['actual']-values['before']
            scores[str(work)]=values
        return scores
    designs=sorted({m['design'] for m in members})
    return dict(selected=members,scores=energy(members),leave_one_design_out=
                {str(d):energy([m for m in members if m['design']!=d]) for d in designs if len(designs)>1})


def main(name,pin):
    src,h=records()
    assert h==SOURCE
    new,t=records(name,pin)
    counts=count_all(name,pin)
    pairs=[]
    controls=[]
    for (i,j,d),a,b in zip(jobs(),src,new,strict=True):
        assert i==a['index']==b['index']
        pairs.append(compare(i,j,d,a['plain'],b['plain']))
        if j['control']:
            controls.append(compare(i,j,d,a['control'],b['control'],j['control']))
    changed=[row for row in pairs if row.get('changed')]
    errors=[row for row in pairs+controls if row['issues']]
    outcome=dict(baseline=h,trial=t,archive=pin,method=sha(Path(__file__).read_bytes()),
        jobs=len(pairs),explicit=len(controls),totals=counts['counts'],eligible_jobs=sum(bool(x.get('hosts')) for x in pairs),
        changed=changed,issues=errors,explicit_changed=[x for x in controls if x.get('changed')])
    if not errors:
        outcome['held']=held(pairs,src,new)
        print(outcome['held']['scores'])
    print('changed',[(x['index'],x['moved'],x.get('detail',{}).get('max_ms')) for x in changed])
    print('issues',[(x['index'],x['issues']) for x in errors])
    (HERE/'results.json').write_text(json.dumps(outcome,indent=1)+'\n')
    with (HERE/'cases.csv').open('w') as f:
        fields='index design degree board seed control old new source midi changed hosts moved complete support80 issues'.split()
        wr=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
        wr.writeheader()
        wr.writerows(pairs+controls)


if __name__=='__main__':main(*sys.argv[1:])

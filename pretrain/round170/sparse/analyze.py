"""Measure musical changes only on discharged, physically verified notes."""
from pathlib import Path
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercises import L
from shapes import shapes
from collections import Counter

def read(file):
    return json.loads(gzip.decompress((L/(file+'.json.gz')).read_bytes()))['rows']

def archived():
    rows=read('native')
    traces=[(k,z)for k,r in rows.items()for z in r.get('slots',[])if z.get('details')]
    labels={}
    for form in ('any','arch','shake','repeat','echo'):
        coll=[(k,r) for k,r in traces if any(form=='any'or form==shape for shape,*_ in shapes(r))]
        danger=[(k,r)for k,r in coll if r['details']['cad']or r['details']['further']]
        rowsafe=[(k,r)for k,r in coll if not any(r['details'][x]for x in ('cad','further','mask','deny'))]
        labels[form]=dict(shaped=len(coll),guarded=len(danger),free=len(rowsafe),
            guarded_roles=dict(Counter(r['role']for k,r in danger)))
    return dict(n=len(rows),traces=len(traces),slots=labels)

def shade(s):
    pcs=s['pcs'];stop=s['ms']
    def time(cond):
        return round(sum(max(0,min(stop,v)-max(0,t))for t,v,m in s['spans'] if cond(m)),2)
    return dict(foreign=time(lambda m:m%12 not in pcs),
                sixth=time(lambda m:(m-s['bass'])%12 in (8,9)and s['role']in ('_','53')),
                tritone=time(lambda m:(m-s['bass'])%12==6 and m%12 not in pcs),
                chord=time(lambda m:m%12 in pcs))

def summary(name,mode='test'):
    rows=read(name+'-'+mode)
    changes={};initial=Counter();after=Counter();types=Counter()
    for k,r in rows.items():
        if not r['changes']:continue
        s=r['changes'][0];j=s['slot'];types[s['kind']]+=1
        a,b=(r[arm]['slots'][j]for arm in ('old','new'))
        initial.update(shade(a));after.update(shade(b))
        elapsed=[]
        for t,u,m,n in s['changes']:
            start,end=[(x-b['tick'])*b['ms']/(b['stop']-b['tick'])for x in (t,u)]
            elapsed.append([round(start,2),round(end,2),m,n])
        changes[k]=dict(i=j,times=elapsed,status=r['status'],before=s['original'],now=s['now'],
                role=a['role'],bass=a['bass'],grip=a['grip'],contacts=len(a['contacts']),
                groups=len(a['groups']),before_shape=shade(a),current_shape=shade(b))
    counts=Counter(r['status']for r in rows.values())
    observations=Counter()
    for r in rows.values():
        for k,v in r['counts'].items():observations[k]+=int(v>0)
    result=dict(n=len(rows),status=dict(counts),types=dict(types),readings=dict(observations),
        before=dict(initial),after=dict(after),actual=sum(r['new'].get('n',0)for r in rows.values()),
        hits=sum(r['new'].get('hits',0)for r in rows.values()),wanted=sum(r['new'].get('wanted',0)for r in rows.values()),
        turns=sum(r['new'].get('lhTurns',0)for r in rows.values()))
    print(name,json.dumps(result),flush=True)
    (L/(name+'-'+mode+'-check.json')).write_text(json.dumps(dict(result=result,changes=changes),indent=1))
    return result
if __name__=='__main__':
    if len(sys.argv)>1:summary(*sys.argv[1:])
    else:
        print(archived())
        (L/'native-summary.json').write_text(json.dumps(archived(),indent=1))

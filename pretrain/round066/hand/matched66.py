"""Pair actual attacks by score, tick and key within each identical request."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture66 import get,spec,cells,pan,keys,delta
from motion.audit import clock,start,stop

def identify(row):
    ms=clock(row)
    right=defaultdict(list)
    for a,u,m,h in pan.keys(row['rows']):
        if h==2:right[a].append((m,u))
    result={}
    for s,f in cells(row):
        times=f['times']
        for z in range(2,len(times)):
            a,b,c=times[z-2:z+1]
            if not all(len(right[t])==1 for t in (a,b,c)):continue
            if min(ms(a,b),ms(b,c))<63 or ms(a,c)>240:continue
            (i,r),(j,t),(k,u)=(right[v][0]for v in [a,b,c])
            x,y=j-i,k-j
            if x*y<0 or min(abs(x),abs(y))<3 or abs(x+y)>12:continue
            key=('rise' if x>0 else 'fall',a,b,c,i,j,k)
            result[key]=ms(c,min(r,t,u))>=32
    return result

def compare(k):
    total=Counter();alarms=[]
    for a,b in zip(get('065',k),get('066',k),strict=True):
        if not a['trace'].get('roll'):continue
        x,y=identify(a),identify(b)
        for key in x.keys()&y.keys():
            tag=key[0]
            total[tag]+=1
            total[tag+'Old']+=x[key]
            total[tag+'New']+=y[key]
            total[tag+'Added']+=y[key]and not x[key]
            total[tag+'Lost']+=x[key]and not y[key]
        total['unpaired']+=len(x.keys()^y.keys())
        d=delta(a,b)
        if d['tempo']or d['left']or x.keys()!=y.keys():alarms.append([a['i'],a['arm'],d])
        for s,f in cells(b):
            a0=start(s);b0=stop(s)
            for row in f['ring66']:
                for t,m,old,new in row.get('edits',[]):
                    for v in [.18,.82,.84]:
                        assert not old<=a0+int(v*(b0-a0))<new
    return dict(counts=total,follow=alarms)
def main():
    report={k:compare(k)for k in keys}
    def total(labels):
        agg=Counter()
        for k in labels:agg.update(report[k]['counts'])
        return agg
    results=dict(archive=spec('066')['after_sha256'],panels=report,combined=total(keys),
                 ordinary=total([k for k in keys if k!='long']),directed=total(['long']))
    (D/'matched.json').write_text(json.dumps(results,indent=1)+'\n')
    print(results['ordinary'],results['directed'])
if __name__=='__main__':main()

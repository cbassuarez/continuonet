"""Matched inputs, whole scalar head, CPU time. Include object memory and raw payload apart."""
from pathlib import Path
import sys,json,time,statistics
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from ablate71 import bank,parameters,fixed
from batch71 import earlier,spec,read,hits
from transfer71 import GROUPS,cases
def size(o):
    seen=set()
    def take(v):
        if id(v)in seen:return 0
        seen.add(id(v))
        return sys.getsizeof(v)+(sum(take(i)for i in v)if type(v)is tuple else 0)
    return take(o)
def main():
    models=bank()
    x=[entry['input']for key in GROUPS for r in read('071',key,cases)for entry in hits(r).values()]
    assert len(x)==447
    earlier.init('071')
    from r071 import chance71 as c,motif70 as m
    times={b:[]for b in models}
    checks={}
    for j in range(10):
        order=(0,4,8)if j%2 else (8,4,0)
        for b in order:
            with fixed(models[b]):
                start=time.process_time_ns()
                check=0.
                for _ in range(20):
                    for a in x:
                        p,q=c.probabilities(a,m.contrast(a))
                        check+=p+q
                ns=(time.process_time_ns()-start)/20/len(x)
            if j:
                assert check==checks[b]
                times[b].append(round(ns))
            else:checks[b]=check
    table={}
    for b,values in times.items():
        data=models[b];p=parameters(data)
        slots=sum(len(row['weights'])for row in data)
        assert slots==44
        table[str(b)]=dict(cpuNs=values,medianNs=statistics.median(values),tupleBytes=size(p),
                    compactJsonBytes=len(json.dumps(data,separators=(',',':')).encode()),
                    payloadBytes=(slots*b//8+16 if b else 8*slots),checksum=checks[b])
    result=dict(archive=spec('071')['after_sha256'],pulses=len(x),passes=20,
          engine=sys.version.split()[0],rows=table)
    (D/'cost.json').write_text(json.dumps(result,indent=1)+'\n')
    print({k:(v['medianNs'],v['tupleBytes'],v['compactJsonBytes'])for k,v in table.items()})
if __name__=='__main__':main()

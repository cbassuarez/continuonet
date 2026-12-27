"""Keep title out of inference, including the contact head. Zip each row to 16 bits per mass."""
from pathlib import Path
import sys, json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit118 import prepare,table,mix,TASKS,LABELS,WORKS,label,evaluate
from observe118 import digest,read,pins
def export():
    doc=read(D/'counts.json')
    ev=read(D/'evaluation.json')
    assert doc['pins']==pins() and ev['source']==digest(D/'counts.json')
    assert ev['code']==digest(D/'fit118.py')
    assert ev['tasks']==evaluate(doc['data'])
    assert not any(r['named']for r in ev['tasks'].values())
    result={}
    for meter,period in [('3/4',3),('6/8',2)]:
        heads=result[meter]={}
        for task in ('contact','rhythm'):
            info=ev['tasks']['keys '+meter+' '+task]
            assert info['pooled']
            hist=prepare(doc['data'],task,False)
            n=TASKS[task][1]
            items=[k for k in sorted(hist)if WORKS[k]['meter']==meter and WORKS[k]['panel']=='keys']
            def entries(x):return [k for k in items if label(k)==x]
            a,b=[table(entries(x),hist,n)for x in LABELS[meter]]
            def code(j,s):
                row=mix(a((j,s)),b((j,s)),.5)
                fixed=[round(65535*v)for v in row]
                assert min(fixed)>0 and max(abs(x/65535-y)for x,y in zip(fixed,row))<.000008
                return fixed
            heads[task]=[[code(j,s)for s in range(-1,n)]for j in range(period)]
    return result
if __name__=='__main__':
    out=export()
    s=json.dumps(out,separators=(',',':'),sort_keys=True)+'\n'
    (D/'pulse118.json').write_text(s)
    print(len(s),sum(len(row)for a in out.values()for b in a.values()for c in b for row in c))

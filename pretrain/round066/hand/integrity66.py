"""Corrupt the decision, the key, or the release. Each must fail the sounding check."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture66 import earlier,pan,jobs,get,cells,keys
from motion.audit import clock

def check():
    spec=earlier.init('066')
    from r066 import hold66
    counts=Counter()
    for k in keys:
        for (_,_,cfg),r in zip(jobs(k),get('066',k),strict=True):
            if not r['trace'].get('roll'):continue
            ns=pan.keys(r['rows']);ms=clock(r)
            for s,f in cells(r):
                a=f['times'][0];unit=round(ms(a,a+1)*960000)
                def test(row,notes=ns):
                    hold66.verify(cfg['seed'],s['event'],row,notes,unit,round(960*s['t']),round(960*(s['t']+s['d'])))
                test(f)
                counts['valid']+=1
                def rejects(label,row,notes=ns):
                    try:test(row,notes)
                    except ValueError:counts[label]+=1
                    else:raise AssertionError((k,r['i'],r['arm'],s['event'],label))
                if f['ring66']:rejects('missing decisions',dict(f,ring66=[]))
                for j,step in enumerate(f['ring66']):
                    if 'edits' not in step:continue
                    for key,value in [('draw',-1.),('score',-1.),('level',-1)]:
                        proof=f['ring66'].copy()
                        proof[j]=dict(step,**{key:value})
                        rejects('false '+key,dict(f,ring66=proof))
                    t,m,b,u=step['edits'][0]
                    def keep(n):return (n[0],n[2],n[3])!=(t,m,2)
                    remaining=[n for n in ns if keep(n)]
                    rejects('missing key',f,remaining)
                    rejects('early release',f,remaining+[(t,b,m,2)])
                    rejects('unplanned extension',f,dict(f,dry66=s['event']))
    out=dict(archive=spec['after_sha256'],results=counts)
    (D/'integrity.json').write_text(json.dumps(out,indent=1)+'\n')
    print(counts)
if __name__=='__main__':check()

"""Quick check of attempts selected before the trial. Always repeat full panels for a checkpoint."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture64 import earlier,get,jobs,pan
from describe64 import summaries
from compare import delta
def probe(k):
    if k.startswith('draw'):
        from draw64 import jobs,get
    else:
        from capture64 import jobs,get
    earlier.init('064')
    rows=[]
    source=[]
    total=0
    for (i,arm,cfg),a in zip(jobs(k),get('063',k),strict=True):
        if (a['trace'].get('wanted_roll')or{}).get('mode')!='wave':continue
        total+=1
        b=json.loads(pan.encode(pan.capture(cfg)))
        x,y=(v['trace'].get('roll') for v in [a,b])
        if x and not y:print('dropped',i,arm,b['trace'].get('attempts'),flush=True)
        if y and not x:print('extra',i,arm,flush=True)
        if not x or not y:continue
        rows.append(b);source.append(a)
        diff=delta(a,b)
        missing={k:v for k,v in diff.items()if (k.startswith('lost') or k in ('bass','registration')) and v}
        if missing or b['issues']!=a['issues'] or x['joined']>y['joined']:
            print('check',i,arm,missing,a['issues'],b['issues'],x['joined'],y['joined'],flush=True)
    print('calls',total,flush=True)
    for m in [source,rows]:
        s=summaries(m)
        print(len(m),s['wave']['repeat16'],s['wave']['runPerStroke'],s['wave']['medians'],s['last']['repeat16'],flush=True)
if __name__=='__main__':probe(sys.argv[1])

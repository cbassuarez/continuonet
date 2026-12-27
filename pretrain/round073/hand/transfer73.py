"""New spelling audit of all 512 cases. The reference takes explicit editor pitches."""
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round071/hand'))
from batch71 import pan,earlier,capture,spec,provenance,hits
from transfer71 import cases,GROUPS
from audit71 import combine,panel
from unittest.mock import patch
import audit71
OUT=D.parents[2]/'local/round073/hand'
def inputs(name,v):
    for tag,c in cases(name):
        # Specify the actual pitches in the previous reader. Keep the test requests unedited.
        if v=='069':
            c['text']=c['text'].replace(':#',':#3' if name=='key' else ':n3')
        yield tag,c
def path(v,name):
    return OUT/(spec(v)['source']+'-'+name+'.json.gz')
def collect(v,name):
    import time
    jobs=list(inputs(name,v))
    rows=[]
    for j,(tag,cfg)in enumerate(jobs):
        t=time.process_time()
        r=capture(cfg);duration=time.process_time()-t
        if not r.get('error'):
            assert r['slots'][7]['must']==((1,) if name=='key' else (11,)),(tag,r['slots'][7])
        rows.append(r)
        if not len(rows)%8:print(v,name,len(rows),sum(bool(x.get('error'))for x in rows),
           sum((x.get('response')or{}).get('status')=='played'for x in rows),round(duration,3),flush=True)
    earlier.write(path(v,name),dict(stamp=provenance(v,jobs,'written'),rows=rows))
def data(v,name,*_):
    if v=='071':v='073'
    payload=json.loads(gzip.decompress(path(v,name).read_bytes()))
    assert payload['stamp']==provenance(v,list(inputs(name,v)),'written')
    return payload['rows']
def check(groups):
    with patch.object(audit71,'read',data):
        out={name:panel(name)for name in groups}
        report=dict(reader=spec('073')['checkpoint'],earlier=spec('069')['checkpoint'],results=out,total=combine(out))
        if tuple(groups)==GROUPS:(D/'transfer.json').write_text(json.dumps(report,indent=1)+'\n')
        print(report['total'])
if __name__=='__main__':
    v=sys.argv[1]
    if v=='check':check(sys.argv[2:]or GROUPS)
    else:
        earlier.init(v)
        for name in sys.argv[2:]:collect(v,name)

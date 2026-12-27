"""Fresh audio remeasurement under the frozen screen. Local project files only."""
import sys,hashlib,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from screen import ROOT,OUT,analyze,ProcessPoolExecutor
import numpy as np
sys.path.insert(0,str(ROOT))
import sound14
def check(f,h):
    assert hashlib.sha256(f.read_bytes()).hexdigest()==h
check(ROOT/'sound14.py','b275391b44f7c3e9d4a2e1d1bd5b684954228b3cd4bbb4dec645468b386fa90b')
index=ROOT/'corpus15/magna/index.json'
check(index,'ae2bbfbd1731c0fcc10cdf01f4adddb1c5242b6f22b5fdc910e97f6ce200bf17')
src=json.loads(index.read_bytes())
def local(k):
    v=src[k]
    path=ROOT.parent/'sources15'/(k+'.mp3')
    check(path,v['sha256'])
    assert v['instrument']=='harpsichord'
    x=sound14.audio(path)[:-35*sound14.RATE]
    assert abs(len(x)/sound14.RATE-v['seconds_scanned'])<.02
    peaks,offset=sound14.taps(x)
    return x,np.asarray(peaks),dict(offset=offset,**{a:v[a] for a in ('player','work','license','url','sha256','seconds_scanned')})
def task(k):
    path=OUT/(k+'.json')
    if path.exists() and '--resume' in sys.argv:return k
    if not src[k]['seconds_scanned']:
        check(ROOT.parent/'sources15'/(k+'.mp3'),src[k]['sha256'])
        path.write_text(json.dumps(dict(key=k,meta=dict(sha256=src[k]['sha256']),runs=0,
                    candidates=0,clocks=[0]*5,accepted=[],excluded='no music after removing credits'))+'\n')
        return k
    return analyze(k,local)
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,r in enumerate(pool.map(task,sorted(src))):
            if i%25==0 or i==504:print(i,flush=True)

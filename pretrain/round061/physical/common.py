from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from contextlib import nullcontext
from copy import deepcopy
from unittest.mock import patch
import sys,json,os,pickle,gzip
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
LOC=ROOT/'local/round061/physical'
SEALED=ROOT/'local/round060/player-8c05a98e33df.zip'
ZIP='9529e292080c6fb400d2e447b433058e29c4b81fe1988117ddea5d2a956782f9'
TMP=LOC/'copy060'
def digest(b):return sha256(b).hexdigest()
def read(path,h):
    b=path.read_bytes()
    assert digest(b)==h
    return json.loads(b)
def cases(held):
    if held:
        data=read(PRE/'round057/transfer/panel.json','4c5b084f5b436c1ccfcc587628f7c9c8b9bd86b026fa97a525818a3c021cf795')
        assert len(data)==24
        return [(f'r058-{i:02}',q['whole'],2*q['width']+1,None)for i,q in enumerate(data)]
    data=read(PRE/'round048/contact/panel.json','16c4c012279bf204ed911965fc434f1b99c9b2545b812d9b81fc470351f4e8e7')
    evidence=read(PRE/'round060/sweeps.json','23a8893daf2507692cf9e2a7a4da9eabb435c4d759501c696a052c21863503b0')
    jobs=[d for d in data if 'study'not in d['cfg']]
    assert len(jobs)==44 and [q['id']for q in jobs]==[r['id']for r in evidence['cases']]
    return [(q['id'],q['cfg'],None,r)for q,r in zip(jobs,evidence['cases'])]
def init():
    assert __debug__ and sys.dont_write_bytecode
    assert digest(SEALED.read_bytes())==ZIP
    LOC.mkdir(parents=True,exist_ok=True)
    with ZipFile(SEALED)as z:
        if not TMP.exists():z.extractall(TMP)
        for k in z.namelist():
            if not k.endswith('/'):assert (TMP/k).read_bytes()==z.read(k)
    os.chdir(TMP)
    sys.path.insert(0,str(TMP))
    import reader
    assert Path(reader.__file__)==TMP/'reader.py'
def tempo(n):
    if not n:return nullcontext()
    import play
    f=play.perform
    def perform(*a,**kw):return f(*a,**dict(kw,clock33=[750000]*n))
    return patch.object(play,'perform',perform)
def save(path,data):
    path.write_text(json.dumps(data,indent=1,allow_nan=False,default=lambda v:v.tolist())+'\n')
def capture(held):
    init()
    import reader
    from r058 import order58
    from r024.strokes import strokes24
    counts=Counter()
    stages=Counter()
    for k,cfg,n,prior in cases(held):
        with tempo(n):
            ordinary=reader.chains(**cfg)
            orig=reader.chains(**cfg,stroke={'mode':'alternate'})
        p=order58.completed(ordinary)
        old=digest(reader.verified60(p))
        log=orig['strokes24']
        assert log['reference']==old and log['source_evidence']==p['round024']['evidence']
        assert strokes24.verify(orig)==reader.verified60(orig)
        if prior:
            assert prior['source']['midi']==old and prior['arms']['alternate']['midi']==log['sha256']
        if n:assert all(t['mpb']==750000 for t in orig['trajectory'])
        counts[log['status']]+=1
        if not log['applied']:stages.update(r['reason']for r in log['declines'])
        (LOC/(k+'.pkl.gz')).write_bytes(gzip.compress(pickle.dumps((p,orig),protocol=5),compresslevel=1,mtime=0))
        print(k,log['status'],flush=True)
    print(counts,stages)
if __name__=='__main__':capture('--held'in sys.argv)

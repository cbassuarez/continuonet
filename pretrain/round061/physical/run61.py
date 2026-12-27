"""Exercise the only reader from an isolated R060 extraction, insert two call hooks in memory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
PIN='26d6e9c09a10221c963fc2b9cb66700f71765eb3c183dd32d9c730d6babd2b5a'
assert digest((D/'reduced61.py').read_bytes())==PIN
init()
import reader,reduced61
from r024.strokes import strokes24 as st
guard,observe=st.guarded,st._observed
def observed(p,ledger,mode,change):
    if 'reduced61' in change:return reduced61.observe(p,ledger,mode,change)
    return observe(p,ledger,mode,change)
def rerun(k,cfg,n):
    p,orig=pickle.loads(gzip.decompress((LOC/(k+'.pkl.gz')).read_bytes()))
    audit=[]
    def guarded(base,allowed,check,*args,**kw):
        q=guard(base,allowed,check,*args,**kw)
        assert allowed and check
        assert p['round024']['evidence']==base['round024']['evidence']
        assert orig['round024']['evidence']==q['round024']['evidence']
        return reduced61.after(base,q,check,diagnostic=audit)
    new=deepcopy(cfg)
    with tempo(n),patch.object(st,'_observed',observed),patch.object(st,'guarded',guarded):
        q=reader.chains(**new,stroke=dict(mode='alternate'))
        assert new==cfg
        assert st.verify(q)==reader.verified60(q)
    (LOC/(k+'.return.gz')).write_bytes(gzip.compress(pickle.dumps((q,audit),protocol=5),compresslevel=1,mtime=0))
    print(k,q['strokes24']['status'],q['strokes24'].get('change',{}).get('reduced61',{}).get('width'),flush=True)
if __name__=='__main__':
    for flag in (True,False):
        for k,cfg,n,_ in cases(flag):rerun(k,cfg,n)

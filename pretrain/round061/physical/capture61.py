"""Unmodified local R061 reader, paired ordinary, explicit-off and explicit alternate calls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c
from common import LOC,D,PRE,ROOT,digest,cases,pickle,gzip,tempo,deepcopy
PIN='0fdacacdd5dd59dce3ecfb170740304a12d92041d0d7689f362451d00bc5282a'
ARCH=ROOT/'local/round061/player-15f7a68cc400.zip'
TMP=LOC/'sealed-15f7a68cc400'
RUNTIME='26d6e9c09a10221c963fc2b9cb66700f71765eb3c183dd32d9c730d6babd2b5a'
def init61():
    c.ZIP,c.SEALED,c.TMP=PIN,ARCH,TMP
    c.init()
    import reader
    assert reader.chains is reader.round061
    assert digest((TMP/'r061/physical/reduced61.py').read_bytes())==RUNTIME
def main():
    init61()
    import reader
    from r024.strokes import strokes24
    from r058 import order58
    for flag in (True,False):
        for k,cfg,n,prior in cases(flag):
            fresh=deepcopy(cfg)
            results={}
            previous=pickle.loads(gzip.decompress((LOC/(k+'.return.gz')).read_bytes()))[0]
            with tempo(n):
                for mode in ('ordinary','alternate','off'):
                    args={} if mode=='ordinary' else dict(stroke=dict(mode=mode))
                    q=reader.chains(**fresh,**args)
                    assert fresh==cfg
                    if mode!='ordinary':
                        assert strokes24.verify(q)==reader.verified61(q)
                    else:
                        reader.verified61(q)
                    results[mode]=q
            (LOC/(k+'.sealed.gz')).write_bytes(gzip.compress(pickle.dumps(results,protocol=5),compresslevel=1,mtime=0))
            prior=results['ordinary']
            off=results['off']
            q=results['alternate']
            log=q['strokes24']
            print(k,'off='+str(prior['round024']['sha256']==off['round024']['sha256']),
                  'arrival='+str('arrival61'in prior['round024']),log['status'],
                  'matches='+str(log['sha256']==previous['round024']['sha256']),flush=True)
if __name__=='__main__':main()

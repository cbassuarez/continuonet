"""Two fixed-clock requests per R057 exercise. Store only local private captures."""
from pathlib import Path
from hashlib import sha256
import sys,json,pickle,gzip,traceback
from copy import deepcopy
D=Path(__file__).resolve().parent
T=D.parents[1]/'transfer'
sys.path.insert(0,str(T))
import baseline57 as ref
OUT=ref.OUT.parent/'brush/native'
PLAN='cd4718e9ec4f2419b957550c08bb9187712c0b347ef539e72d8bcd8525f88d5e'
BASE='0937686ad04ddcc2f4bd8ae33bfc79a497f609c3deb6b547bc0cbe1908fcbd8e'
sha=lambda b:sha256(b).hexdigest()
def init():
    ref.checked(D/'PLAN.md',PLAN)
    jobs=ref.load()
    old=json.loads(ref.checked(T/'baseline.json',BASE))
    assert old['archive']==ref.ZIP and old['lock']==ref.LOCK
    ref.checked(T/'baseline57.py',old['script'])
    ref.init()
    return jobs,old['rows']
def main():
    jobs,old=init()
    import reader
    OUT.mkdir(parents=True,exist_ok=True)
    for j,(job,want) in enumerate(zip(jobs,old,strict=True)):
        result=dict(index=j,job=job)
        for mode in ('ordinary','directed'):
            cfg=deepcopy(job['whole'])
            if mode=='directed':cfg.update(stroke=dict(mode='alternate'))
            origin=deepcopy(cfg)
            try:
                with ref.driver.fixed33.fixed(2*job['width']+1):
                    p=reader.chains(**cfg)
                assert cfg==origin
                digest=sha(reader.verified56(p))
                if mode=='ordinary':assert digest==want['midi']
                result[mode]=dict(cfg=cfg,midi=digest,p=p)
            except Exception:
                result[mode]=dict(cfg=cfg,error=traceback.format_exc()[-800:])
        raw=gzip.compress(pickle.dumps(result,protocol=5),compresslevel=1,mtime=0)
        path=OUT/f'{j:02d}.pkl.gz'
        path.write_bytes(raw)
        path.with_suffix('.sha').write_text(sha(raw))
        log=result['directed'].get('p',{}).get('strokes24',{})
        print(j,log.get('status'),log.get('change',{}).get('slot'),log.get('reference')==want['midi'],
              result['ordinary'].get('error',''),result['directed'].get('error',''),flush=True)
if __name__=='__main__':main()

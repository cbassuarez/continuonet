import os,sys,json,hashlib
from pathlib import Path
from unittest.mock import patch
from cases import DEV,config
for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
HERE=Path(__file__).resolve().parent
VER=sys.argv[1]
ROOT=HERE.parents[1]
pin=json.loads((ROOT/f'pretrain/round{VER}/candidate.json').read_text())
P=ROOT/f'local/round{VER}'/pin['source']
assert hashlib.sha256(P.with_suffix('.zip').read_bytes()).hexdigest()==pin['after_sha256']
os.chdir(P)
sys.path.insert(0,str(P))
import reader,play,decisions,voices,sonority9,legacy06,keyaudit
grip=decisions.grip_path
check=legacy06._check
def trace(c):
    row={'setup':c,'paths':[],'stages':[]}
    def watch(sl,*args,**kw):
        path=grip(sl,*args,**kw)
        cp=voices.audit(sl,path)
        row['paths'].append(dict(missing=cp['unprepared'],motion=cp['required_motion'],parallel=cp['parallels'],path=path))
        return path
    def listen(p,raw,uid,log):
        result=sonority9.analyze(raw,p)
        row['stages'].append(dict(cp=p['counterpoint']['unprepared'],path=[s['voicing']for s in p['structure']],summary=result['summary'],keys=list(result.keys()),issues=result.get('events',[])))
        return check(p,raw,uid,log)
    with patch.object(decisions,'grip_path',watch),patch.object(legacy06,'_check',listen):
        try:p=reader.chains(**c)
        except ValueError as exc:row.update(failed=str(exc)[:700])
        else:row.update(midi=hashlib.sha256(reader.verified24(p)).hexdigest())
    return row
if __name__=='__main__':
    data={}
    for i,case in enumerate(DEV):
        for j in range(2):
            name=case[0]+str(j)
            r=data[name]=trace(config(case,76900+i*2+j))
            print(name,len(r['paths']),[(a['missing'],a['parallel'])for a in r['paths'][:1]],[(a['cp'],a['summary']['unprepared'])for a in r['stages'][:1]],r.get('failed','')[-180:],flush=True)
    (HERE/f'dev{VER}.json').write_text(json.dumps(data,default=lambda x:x.item()))

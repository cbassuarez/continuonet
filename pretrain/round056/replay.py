"""Independent Python replay of the browser's actual multi-pass seed and inferred style."""
from pathlib import Path
import sys,json,os
from hashlib import sha256
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/'dev'))
import sequence
read=lambda path:json.loads(path.read_bytes())
info=read(D/'routes.json')['info']
script=sequence.bridge((ROOT.parent/'cbassuarez.github.io/public/labs/continuonet/bridge.py').read_bytes())
assert sha256(script).hexdigest()==info['transportBridge']
p=ROOT/'local/round056'/info['source']
assert sha256(p.with_suffix('.zip').read_bytes()).hexdigest()==info['model']
sys.path.insert(0,str(p))
os.chdir(p)
scope={}
exec(compile(script,'bridge.py','exec'),scope)
report=read(D/'live.json')
assert info['session']==report['session'] and not report['errors']
verified={}
for name,record in report['cases'].items():
    if not name.startswith('return-r056-'):continue
    hit,=record['heard']
    sent,=[s for s in record['sent'] if s['seed']<=hit['seed']<s['seed']+4]
    answer=json.loads(scope['realize'](json.dumps(sent['config'])))
    assert hit['seed']==answer['seed'] and hit['midi']==answer['sha256'] and hit['notes']==len(answer['notes'])
    verified[name]=dict(sha256=answer['sha256'],seed=hit['seed'],meter=sent['meter'],style=sent['style'],contacts=hit['notes'])
assert len(verified)==2
print(verified)
(D/'replay.json').write_text(json.dumps(dict(session=info['session'],verified=verified),indent=1)+'\n')

"""Compare the archive with the exact delivered seeds of the earlier R043 run."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from round025.parity import check as audit

def main(player):
    baseline=D.parent/'round043/accepted.json'
    prior=json.loads(baseline.read_bytes())
    assert prior['passed']
    cases,palette=audit.requests()
    package=audit.player(player,44)
    fixed=[(dict(c,config=dict(c['config'],seed=r['seed']),tries=1),dict(r,declined=[])) for c,r in cases]
    direct=audit.direct(fixed,44)
    bridge=audit.adapter(fixed,palette)
    del bridge['responses']
    passed=direct==prior['direct'] and bridge==prior['bridge']
    result=dict(player=package,direct=direct,bridge=bridge,passed=passed,reference=sha256(baseline.read_bytes()).hexdigest())
    (D/'accepted.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert passed
    print('Exact delivered seeds passed')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

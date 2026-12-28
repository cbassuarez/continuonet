"""Check the recording summaries, absence of release leakage and model example counts."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from observe159 import record
from compare159 import run
from space159 import compare

def main():
    for arm in ('fit','004','005'):
        assert (D/(arm+'.json')).exists()and (D/(arm+'-roles.json')).exists()
        record(arm)
        run(arm)
    from hashlib import sha256
    for file in ('fit.json','fit-roles.json','observe159.py','compare159.py'):
        assert sha256((D/file).read_bytes()).hexdigest() in (D/'LOCK.md').read_text()
    compare()
    data=json.loads((D/'capacity.json').read_bytes())
    assert data['coverage']['changed']==260
    assert data['differences']['3-lost-free']==202 and data['stats']['2-now-all'].get('free',0)==0
if __name__=='__main__':main()

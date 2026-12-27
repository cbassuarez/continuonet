"""Recover per-response fingerprints behind the accepted R053 aggregate."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round054/accepted'
PRIOR=D.parents[1]/'round053/accepted.json'
sys.path.insert(0,str(ROOT/'pretrain'))
from round025.parity import check as audit

def fixtures():
    cases,palette=audit.requests()
    fixed=[(dict(c,config=dict(c['config'],seed=r['seed']),tries=1),dict(r,declined=[])) for c,r in cases]
    assert len(fixed)==185 and sum(len(r['declined']) for _,r in cases)==4
    assert all(f['seed']==f['config']['seed'] and not f['declines'] for f in palette)
    # No retries, including palette requests whose original allowance was four.
    return fixed,[dict(f,config=dict(f['config'],tries=1)) for f in palette]

def baseline():
    prior=json.loads(PRIOR.read_bytes())
    assert prior['passed']
    cases,palette=fixtures()
    answers=[('requests' if i<175 else 'repertoire',r['seed'],r['sha256'],r['ledger'])
             for i,(c,r) in enumerate(cases)]
    assert audit.digest(answers)==prior['direct']['ordered_digest']
    return prior,cases,palette

def main():
    prior,cases,palette=baseline()
    seal=ROOT/'local/round053'/('player-'+prior['player']['model'][:12])
    assert audit.player(seal,53)==prior['player']
    previous=audit.adapter(cases,palette)
    responses=previous.pop('responses')
    assert previous==prior['bridge']
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'responses53.json').write_text(json.dumps(responses)+'\n')
    print('Confirmed 185 delivered reference pairs and replayed 220 bridge digests.')

if __name__=='__main__':main()

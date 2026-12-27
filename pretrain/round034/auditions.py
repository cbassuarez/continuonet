"""Reissue all R033 material, including the controlled-clock studies and adaptive requests."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round033 import auditions as prior

def main(player):
    prior.HERE=HERE
    prior.inherited(player)
    prior.examples(player)
    before=prior.parent.read(HERE.parent/'round033/takes.json')
    now=prior.parent.read(HERE/'takes.json')
    assert set(before['cases'])==set(now['cases'])
    for k,row in before['cases'].items():
        assert row['sha256']==now['cases'][k]['sha256'],k
        assert row.get('schedule')==now['cases'][k].get('schedule'),k
    assert before['pulsePairs']==now['pulsePairs']
    print(len(now['cases']),'unchanged schedules')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

"""Summarize the independent windows and two counterexamples preserved during development."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent;PRE=HERE.parent;L=PRE.parent/'local'
def read(p):return json.loads(p.read_bytes())
def save(p,a):p.write_text(json.dumps(a,indent=1)+'\n')
def main():
    a=PRE/'round071';b=PRE/'round072'
    inputs={}
    for idx in [3,6]:
        r=read(L/a.name/f'hand/pairs-{idx}-300.json')
        assert r['version']==read(a/'candidate.json')['checkpoint']
        assert r['counts']['calls']==r['count']==96 and not r['counts']['refused']
        assert len(r['examples'])==r['counts']['pairs']
        inputs[str(idx)]=r
    save(a/'hand/pairs.json',inputs)
    old,new=[read(L/b.name/f'hand/chain-{v}-752000-0.json')for v in ('071','072')]
    assert old['parent']==read(a/'candidate.json')['after_sha256'] and new['parent']==read(b/'candidate.json')['after_sha256']
    assert old['span']==8 and new['span']==16
    for k in ('source','middle','lastBlock'):assert old['configuration'][k]==new['configuration'][k]
    for i,j in zip(old['records'],new['records'],strict=True):
        assert i[0]==j[0]and i[1]=='same'
        if j[1]=='isolated':assert i[2]in j[2:]
    save(b/'hand/chain.json',dict(old=old,new=new))
if __name__=='__main__':main()

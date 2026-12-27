from pathlib import Path
import os,sys,json,hashlib
from unittest.mock import patch
D=Path(__file__).resolve().parent
Q=D.parents[1]/'round046/challenge'
L=D.parents[2]/'local/round047/coverage'
ROOT=D.parents[2]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(v):return json.dumps(v,default=lambda n:n.item() if hasattr(n,'item') else str(n))
refs=read(Q/'results.json')['pins']['candidate']
P=ROOT/'local/round046'/refs['player']
assert __debug__ and sys.dont_write_bytecode
assert sha(P.with_suffix('.zip'))==refs['archive']
for name,h in read(P/'r046/manifest.json')['files'].items():assert sha(P/name)==h
assert sha(Q/'panel.json')==read(Q/'frozen.json')['panel']
panel=read(Q/'panel.json')
src=ROOT/'local/round046/challenge'/(P.name+'.json')
assert sha(src)==refs['capture']
seals=read(src)['results']
sys.path.insert(0,str(P))
os.chdir(P)
import reader,legacy06,keyaudit,substitution15,play
from r028 import ground28
from r029 import join29
from r044 import back44
from r046 import lead46
from r024.ledger24 import fingerprint
native=legacy06._check
def trace(p,mid,uid,log):
    try:return native(p,mid,uid,log)
    finally:
        print(log.get('stage'),log.get('weak'),log['sha256'])
        for j in (20,23):
            s=p['structure'][j]
            line=p['voicelines'][j]
            print(j,s['text'],s['voicing'],s['must'],str(line)[:470])
            print([(n['m'],n['kind'],round(960*(n['on']-s['t'])),round(960*(n['end']-s['t']))) for n in p['actions'] if n['i']==j])
        (L/(log['sha256'][:10]+'.json')).write_text(dump(p))
if __name__=='__main__':
    with patch.object(legacy06,'_check',trace):
        try:q=reader.chains(**panel[30]['cfg'])
        except reader.NoReading as ex:assert str(ex)==seals[30]['reason']

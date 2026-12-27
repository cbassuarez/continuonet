"""Collect native proposal differences in memory while preserving all validations."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import os
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
P=ROOT/'local/round025/player-1acd560c21ab'
OLD=ROOT/'pretrain/round025/stress'
OUT=ROOT/'local/round026/binds'
PIN='1acd560c21ab9bf5cf72e46e59a13850cb1da85c9ef70761b8460fb2e59869fa'

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def check():
    manifest=json.loads((P/'r025/manifest.json').read_bytes())
    assert manifest['sha256']==PIN and all(digest(P/k)==v for k,v in manifest['files'].items())
    assert digest(OLD/'frozen.json')=='ec3b9912759bff82b83cc8f4fee63f75d7b4e356e1bc519e11167fcecd51e858'
    assert digest(OLD/'results.json')=='8dae5f707db20523d60ebd354ae09bc579295b1e341b21d97537659dc4ecc536'

def save(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=1,allow_nan=False)+'\n')

os.chdir(P)
sys.path[:0]=[str(P),str(HERE)]
import reader
from r024 import arrival24,ledger24
from r025.anticipate import anticipate25
import legacy06,keyaudit,substitution15,voice15,voice11,keybed,play


def panel():
    runs=json.loads((OLD/'results.json').read_bytes())['results']
    schedule=json.loads((OLD/'frozen.json').read_bytes())['requests']
    return [dict(i=i,expected=result['result'],**spec) for i,(spec,result) in enumerate(
        zip(schedule,runs,strict=True)) if result['native']=='Changed earlier attack']

def contacts(p):
    return [tuple(n) for n in keyaudit.decode(legacy06.encode(p))[0]]

def diff(base,p,cut):
    a,b=contacts(base),contacts(p)
    prefix=lambda x:[n for n in x if n[0]<cut or n[-1]!=2]
    before=[n for n in prefix(a) if n not in b]
    after=[n for n in prefix(b) if n not in a]
    paths=[i for i,(s,t) in enumerate(zip(base['structure'],p['structure'],strict=True)) if s!=t]
    vv=[(i,[k for k in x.keys()|y.keys() if x.get(k)!=y.get(k)]) for i,(x,y) in
        enumerate(zip(base['voicelines'],p['voicelines'],strict=True)) if x!=y]
    return dict(before=before,after=after,structure=paths,voices=[(i,sorted(v)) for i,v in vv])

def observe(spec,details=False):
    native=arrival24.verify
    log=[]
    def verify(base,p,target):
        cut=target['start']
        delta=diff(base,p,cut)
        log.append(delta)
        if details and not len(log)>1:
            for name,obj in [('base',base),('offer',p)]:
                save(OUT/(str(spec['i'])+name+'.json'),dict(actions=obj['actions'],voicelines=obj['voicelines'],
                     structure=obj['structure'],assignments=obj['fingering']['assignments'],trace=obj['round022'],
                     cadence=obj['cadential'],trajectory=obj['trajectory']))
        try:
            return native(base,p,target)
        except (ValueError,AssertionError) as exc:
            delta['reason']=str(exc)
            raise
    with patch.object(arrival24,'verify',verify):
        p=reader.round025(**spec['cfg'])
    assert reader.performance(p)['midi']==spec['expected']
    assert p['round024']['arrival24']['declined']=='Changed earlier attack'
    return dict(i=spec['i'],hash=spec['expected'],attempts=log,record=p['round024']['arrival24'])

if __name__=='__main__':
    check()
    results=[]
    for spec in panel():
        item=observe(spec,details=True)
        results.append(item)
        print(spec['i'],spec['name'],spec['degree'],spec['cfg']['instrument'],spec['cfg']['seed'],len(item['attempts']),item['attempts'][0] if item['attempts'] else '-')
    check()
    save(HERE/'diagnosis.json',results)

"""Reproduce the two locked native readers separately, writing only the local evidence."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import traceback

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round039/transfer'
PINS={
    'round038/player-16c2763d2d43':'782938bdeb41d9b4dfa7d118158bf5b725aef2a4eae5547788a2d6f9babbe669',
    'round039/player-4229d35dfbfe':'c62a35688a04e33beefb675fbd6d6a41ca64986f73c839c4e99ca72a4f4947e7',
}
FREEZE='5cde0071385251909e97396484276b5fc8895b337141fa79e39d4b69e5c238e2'


def digest(v):
    return sha256(v).hexdigest()


def encode(v):
    return json.dumps(v,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()


def fp(v):
    return digest(encode(v))


def checked(path,wanted):
    data=path.read_bytes()
    assert digest(data)==wanted,path
    return data


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    pin=json.loads(checked(HERE/'frozen.json',FREEZE))
    checked(HERE/'PLAN.md',pin['plan'])
    checked(HERE/'freeze.py',pin['method'])
    panel=json.loads(checked(HERE/'panel.json',pin['panel']))
    assert len(panel)==96
    return panel,pin


def init(name):
    player=ROOT/'local'/name
    manifest=json.loads((player/('r'+name[5:8])/'manifest.json').read_bytes())
    assert manifest['sha256']==fp(manifest['files']) and manifest['sha256'].startswith(player.name[7:])
    for path,check in manifest['files'].items():checked(player/path,check)
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert Path(reader.__file__).parent==player


def measure(item):
    import reader,keyaudit,substitution15,mr09
    from r024.physical.physical24 import analyze
    from r029 import join29
    try:
        p=reader.chains(**item['cfg'])
    except reader.NoReading as exc:
        return dict(status='declined',reason=str(exc))
    tr=p['round024']
    midi=reader.verified24(p)
    raw=keyaudit.decode(midi)
    notes,tempo,ppq=raw
    rows=p['fingering']['assignments']
    assert ppq==960 and digest(midi)==tr['sha256']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert notes==sorted((round(n['on']*ppq),round(n['end']*ppq),n['m'],
                         0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    summary=analyze(p,raw)['summary']
    try:
        join29.complete(p,join29.sevenths(p,None),rows)
        complete=True
    except (ValueError,AssertionError) as exc:complete=str(exc)
    assert reader.verified24(p)==midi
    return dict(status='played',model=tr['model'],midi=digest(midi),fingers=fp(rows),assignments=rows,
                clock=tempo,notes=notes,actions=p['actions'],structure=p['structure'],
                score={k:p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')},
                ground=tr.get('ground28',{}),details=tr['details']['approaches'],omit=tr['omit'],
                complete=complete,unresolved=summary['unresolved_exact'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'])


def trial(payload):
    index,item=payload
    try:
        r=measure(item)
        return dict(index=index,**r)
    except Exception:return dict(index=index,status='error',error=traceback.format_exc())


def main():
    panel,manifest=jobs()
    LOCAL.mkdir(parents=True,exist_ok=True)
    for name,check in PINS.items():
        checked((ROOT/'local'/name).with_suffix('.zip'),check)
        rows=[]
        with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(name,)) as pool:
            for i,r in enumerate(pool.map(trial,enumerate(panel))):
                assert r['index']==i
                if 'error' in r and not any('error' in row for row in rows):print(r,flush=True)
                rows.append(r)
                if (i+1)%16==0:print(name,'finished',i+1,'errors',sum('error' in v for v in rows),flush=True)
        raw=encode(dict(archive=check,panel=manifest['panel'],method=digest(Path(__file__).read_bytes()),results=rows))
        path=LOCAL/(name.split('/')[-1]+'.json')
        if path.exists():assert path.read_bytes()==raw
        else:path.write_bytes(raw)
        print(name,digest(raw),flush=True)


if __name__=='__main__':main()

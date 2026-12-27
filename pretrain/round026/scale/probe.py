"""Trace ordinary and explicit R025 calls, without changing any score function."""
import argparse
from collections import Counter, defaultdict
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys

for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
STORE=LOCAL/'round026/scale'
PLAYER=LOCAL/'round025/player-1acd560c21ab'
BRANCHES={
    'beats15:149':('group',),'meter12:109':('depth',),'interaction11:121':('complete','independent'),
    'choice20:55':('name','mode'),'pulse20:40':('key','mode'),'pulse20:55':('mode',),
    'r022/cadence/policy:64':('name',),'r022/movement/movement22:185':('movement_width',),
    'r025/opening/touch25:68':('mode',),'gait12:256':('head',),
    'performer9:27':('mode',),'play:362':('head',),'boundary28:127':('boundary_mode',),
    'play:476':('profile',),'ornament11:89':('fam',)}


def pinned(path,expect):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expect,path
    return json.loads(raw)


def requests(panel):
    if panel=='audition':
        source=pinned(LOCAL/'round025/takes-player-1acd560c21ab/source.json',
            'd0ad12bd650b1f6797e5453477357a39cef8dec3d08090b4cda48b391a5f0174')
        expected=json.loads((ROOT/'pretrain/round025/takes.json').read_bytes())
        assert expected['checkpoint']==source['checkpoint']
        for name,case in source['takes'].items():
            if name in ('pulse-1','pulse-2','pulse-3'):
                continue  # R024 editorial treatments require an external intervention.
            yield name,case['config'],expected['cases'][name]['sha256']
        return
    bank=pinned(LOCAL/'round023/validation/50e43788b5e3-full-modes.json',
        '6c791cb88aed786be1b7b6ab3f919229d0b2271f8328169450a79981b934bb1c')['rows']
    expected=pinned(LOCAL/'round024/ledger-player-5ac06f1b0ab5/index.json',
        '8aea4bd8c1f80b7aae9da28cb861707335c7fd1528decbb14214876ae65d53a6')['rows']
    for i,case in enumerate(bank):
        if (case['panel']=='modes') != (panel=='modes'):
            continue
        ref=expected[i]
        yield str(i),dict(case['config'],seed=ref['seed']),ref['sha256']


def collect(panel):
    assert __debug__
    assert sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()=='f2a3478e876e45a165e5bbf1b3862e4f565a643198040ede7bc0d4fbf058b13f'
    manifest=json.loads((PLAYER/'r025/manifest.json').read_bytes())
    for name,digest in manifest['files'].items():
        assert sha256((PLAYER/name).read_bytes()).hexdigest()==digest,name
    os.chdir(PLAYER)
    cases=list(requests(panel))
    prefix=str(PLAYER)+'/'
    files=set()
    lines=defaultdict(set)
    branches=defaultdict(set)
    def opened(event,args):
        if event=='open' and isinstance(args[0],str) and args[0].endswith(('.json','.npz')):
            files.add(args[0].removeprefix(prefix))
    def covered(code,line):
        src=code.co_filename
        if src.startswith(prefix):
            lines[src[len(prefix):]].add(line)
            address=src[len(prefix):-3]+':'+str(line)
            if address in BRANCHES:
                frame=sys._getframe(1).f_locals
                def value(key):
                    if key=='movement_width':
                        return len(frame['weights']['W'])
                    if key=='boundary_mode':
                        return frame['row']['mode']
                    return frame[key]
                branches[address].add(' '.join(str(value(k)) for k in BRANCHES[address]))
                return
        return sys.monitoring.DISABLE
    sys.addaudithook(opened)
    sys.monitoring.use_tool_id(3,'scale')
    sys.monitoring.register_callback(3,sys.monitoring.events.LINE,covered)
    sys.monitoring.set_events(3,sys.monitoring.events.LINE)
    sys.path.insert(0,str(PLAYER))
    import reader
    assert Path(reader.__file__).parent==PLAYER
    mismatch=[]
    results=[]
    kinds=Counter()
    for name,cfg,expected in cases:
        try:
            p=reader.chains(**cfg)
            actual=sha256(reader.verified25(p)).hexdigest()
            results.append([name,actual])
            if actual!=expected:
                mismatch.append(name)
            for a in p['actions']:
                kinds[a['hand']+'/'+a['kind']]+=1
        except Exception as exc:
            print(name,repr(exc)[:140])
            mismatch.append(name)
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)>115:
            for module in list(sys.modules.values()):
                if str(getattr(module,'__file__','')).startswith(prefix):
                    for obj in tuple(vars(module).values()):
                        if hasattr(obj,'cache_info') and hasattr(obj,'cache_clear') and obj.cache_info().currsize>2:
                            obj.cache_clear()
            gc.collect()
    sys.monitoring.set_events(3,0)
    STORE.mkdir(parents=True,exist_ok=True)
    report=dict(panel=panel,model=manifest['sha256'],calls=len(cases),mismatch=mismatch,
                output=sha256(json.dumps(results).encode()).hexdigest(),files=sorted(files),kinds=kinds,
                branches={k:sorted(v) for k,v in branches.items()},
                lines={f:sorted(v) for f,v in lines.items()})
    (STORE/(panel+'.json')).write_text(json.dumps(report,sort_keys=True)+'\n')
    print(panel,len(cases),mismatch,len(report['files']),len(lines),flush=True)
    assert len(results)==len(cases)
    # Four R025 saved auditions had a fixed left hand or clock. Exercise
    # their public controls directly here and preserve that distinction.
    assert mismatch==(['pulse-dotted','pulse-even','pulse-three','opening-up'] if panel=='audition' else [])


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('panel',choices=['ordinary','modes','audition'])
    collect(arg.parse_args().panel)

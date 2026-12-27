"""Independent sealed-player replay. One process per numerical thread."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round033/recognize'
BASE=ROOT/'local/round031/player-a3989ae6308c'
BASE_ZIP='77a7e48f9af4ec6aa5306d70cec829e0b9ea48dadc98c770f97e78ae44604169'
PANEL='bb91db7c0a1c96d58e3048ee7614e400d7ef96ce026dcdd6122287c641cf151f'
PLAN='a5ff408e54ac7f340b9e63969951b29d0f2348b16a5957589b3f68492c04faaf'
DATA=json.loads((HERE/'panel.json').read_bytes())
CLOCK=750000

def digest(x):
    return sha256(x).hexdigest()

def encode(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()

def pins(player,dance):
    assert __debug__ and digest((HERE/'panel.json').read_bytes())==PANEL
    assert digest((HERE/'PLAN.md').read_bytes())==PLAN
    manifest,=player.glob('r0*/manifest.json')
    archive=player.with_suffix('.zip')
    zhash=digest(archive.read_bytes())
    if player==BASE:
        assert zhash==BASE_ZIP and not dance
    with ZipFile(archive) as z:
        assert z.read(str(manifest.relative_to(player)))==manifest.read_bytes()
    meta=json.loads(manifest.read_bytes())
    assert meta['sha256']==digest(encode(meta['files']))
    assert all(digest((player/f).read_bytes())==h for f,h in meta['files'].items())
    return dict(checkpoint=meta['sha256'],archive=zhash,plan=PLAN,panel=PANEL,
                replay=digest(Path(__file__).read_bytes()),dance=dance)

def init(player):
    global reader,keyaudit,substitution15,play
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15,play
    assert Path(reader.__file__).parent==player

def fixed(events):
    original=play.perform
    def perform(*args,**kw):
        return original(*args,**dict(kw,clock33=[CLOCK]*events))
    return patch.object(play,'perform',perform)

def read(q,clock):
    count=2*len(q['text'].replace('|',' ').split())+1
    before=encode(q)
    try:
        with fixed(count) if clock=='fixed' else nullcontext():
            p=reader.chains(**q)
    except reader.NoReading as err:
        return dict(declined=str(err)[-950:])
    assert before==encode(q)
    assert p['instrument']==q['instrument'] and p['seed']==q['seed']
    assert p['round024']['style']==q['style']
    assert list(p['time_signature'])==list(map(int,q['meter'].split('/')))
    midi=reader.verified24(p)
    notes,tempo,ticks=keyaudit.decode(midi)
    assert ticks==960 and tempo and tempo[0][0]==0
    assert keyaudit.scan(notes,tempo,ticks)['passed']
    assert substitution15.verify(notes,tempo,ticks,p['fingering']['assignments'])
    assert sorted((round(r['on']*ticks),round(r['end']*ticks),r['m'],
                   0 if r['bass'] else 1 if r['hand']=='L' else 2) for r in p['actions'])==notes
    if clock=='fixed':
        assert all(v==CLOCK for a,v in tempo) and all(e['mpb']==CLOCK for e in p['trajectory'])
    score=[(s['t'],s['d'],s['b'],s['text']) for s in p['structure']]
    assert len(score)==len(p['bass'])==count and score[-1][:2]==(24,3)
    assert [(t+12,d,b,f) for t,d,b,f in score[:count//2]]==score[count//2:-1]
    return dict(midi=digest(midi),score=score,tempo=tempo,notes=notes)

def replay(task):
    clock,line,meter,instrument,seed,dance=task
    common=dict(**DATA['grounds'][line],**DATA['common'],meter=meter,instrument=instrument,seed=seed)
    if dance:common['upper']='dance'
    frozen=encode(common)
    def by_style(style):
        q=dict(common,style=style)
        assert encode({k:v for k,v in q.items() if k!='style'})==frozen
        return read(q,clock)
    rows={style:by_style(style) for style in DATA['styles'][meter]}
    checks={}
    if line==0 and seed==DATA['seeds'][0]:
        first=next(iter(rows))
        assert rows[first]==by_style(first)
        for style in (*DATA['aliases'][meter],'unspecified'):
            checks[style]=by_style(style)
    for key in ('score','tempo') if clock=='fixed' else ('score',):
        assert len({encode(r[key]) for r in (*rows.values(),*checks.values()) if key in r})<=1
    return dict(clock=clock,line=line,common=common,input=digest(frozen),rows=rows,checks=checks)

def jobs(dance):
    return [(clock,line,meter,ins,seed,dance)
            for clock in ('fixed','ordinary') for line in range(len(DATA['grounds']))
            for meter in DATA['styles'] for ins in DATA['instruments'] for seed in DATA['seeds']]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('player',type=Path,nargs='?',default=BASE)
    ap.add_argument('--jobs',type=int,choices=(1,2,3,4),default=2)
    ap.add_argument('--dance',action='store_true')
    ap.add_argument('--score-only',action='store_true')
    args=ap.parse_args()
    player=args.player.resolve()
    info=pins(player,args.dance)
    name=info['checkpoint'][:12]+('-dance' if args.dance else '')
    path=OUT/(name+'.jsonl')
    OUT.mkdir(parents=True,exist_ok=True)
    tasks=jobs(args.dance)
    if not args.score_only:
        start=time.monotonic()
        with ProcessPoolExecutor(max_workers=args.jobs,initializer=init,initargs=(player,)) as pool:
            with path.open('wb') as f:
                f.write(encode(info)+b'\n')
                for i,r in enumerate(pool.map(replay,tasks),1):
                    f.write(encode(r)+b'\n')
                    f.flush()
                    if i==1 or i%12==0:
                        print(name,i,len(tasks),round(time.monotonic()-start,1),'s',flush=True)
    header,*rows=map(json.loads,path.read_bytes().splitlines())
    assert header==info and len(rows)==len(tasks)
    for t,r in zip(tasks,rows,strict=True):
        q=r['common']
        assert t==(r['clock'],r['line'],q['meter'],q['instrument'],q['seed'],args.dance)
        assert set(r['rows'])==set(DATA['styles'][t[2]]) and digest(encode(q))==r['input']
    sys.path.insert(0,str(HERE))
    from score import report
    report(name,dict(info,observations=digest(path.read_bytes())),rows,DATA)

if __name__=='__main__':
    main()

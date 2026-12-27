"""Sealed single-process release regression. The panel is independent of player logs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[var]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round034/stress'
BASE=ROOT/'local/round033/player-646faf48671a'
BASEZIP='f9a231b02e526dd382467725d28baf17348c6da779c44b5ac29b37b1ce8966c4'
PANEL='0afc8d23ce4da749281bd759db15ed388c14a1e99d23e03d95d7eb2e55188dfd'
PLAN='9498440ef7439766720f02746846b4fd738c90dd992a6cc7852e3bc9fe62664f'

def encode(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()

def hash_bytes(x):return sha256(x).hexdigest()
def digest(x):return hash_bytes(encode(x))
def file(path):return hash_bytes(path.read_bytes())

def requests():
    d=json.loads((HERE/'panel.json').read_bytes())
    for design,key,meter,text,finish in d['exercises']:
        for ins in d['instruments']:
            for school in d['schools']:
                n=(4 if ins=='harpsichord' else 2) if school=='continuo' else 1
                for seed in d['seeds'][:n]:
                    for bpm in d['quarter_bpm']:
                        cfg=dict(text=text,key=key,meter=meter,instrument=ins,school=school,
                                 seed=seed,bpm=bpm,passes=2,timing='micro')
                        if finish:cfg['finish']=finish
                        yield dict(design=design,config=cfg)

def setup(player,tasks):
    assert __debug__ and file(HERE/'panel.json')==PANEL and file(HERE/'PLAN.md')==PLAN
    archive=player.with_suffix('.zip')
    manifest,=player.glob('r0*/manifest.json')
    info=json.loads(manifest.read_bytes())
    assert info['sha256']==digest(info['files'])
    with ZipFile(archive) as z:
        assert z.read(str(manifest.relative_to(player)))==manifest.read_bytes()
    assert all(file(player/name)==v for name,v in info['files'].items())
    if player==BASE:assert file(archive)==BASEZIP
    os.chdir(player)
    sys.path.insert(0,str(player))
    global reader,keyaudit,substitution15,mr09
    import reader,keyaudit,substitution15,mr09
    assert Path(reader.__file__).parent==player
    return dict(checkpoint=info['sha256'],archive=file(archive),panel=PANEL,plan=PLAN,
                requests=digest(tasks),script=file(Path(__file__)))

def obligations(p,notes):
    signs=[]
    bykey={(a,k):n for n in notes for a,b,k,h in [n]}
    assert len(bykey)==len(notes)
    def exact(a,k,end=None):
        n=bykey[a,k]
        assert n[3]==2 and n[1]>a and (end is None or n[1]==end)
        return n
    for row in p['voicelines']:
        hit=row.get('close07',{})
        path=row.get('clausula09')
        if hit.get('result')!='played':
            assert path is None
            continue
        played=[exact(t,m) for t,m in zip(hit['onsets'],hit['keys'],strict=True)]
        assert played[-1][1]>=hit['end']
        sign=dict(slot=row['slot'],role=hit['role'],required=hit['end'],played=played)
        if path:
            at=path['boundary']
            assert at==hit['end']
            ext=[exact(a,k,b) for a,b,k,*_ in path['extension']]
            assert ext and played[-len(ext):]==ext and ext[-1][1]==at
            held=[]
            for a,b,k in path['held_at_start']:
                n=bykey[a,k]
                assert n[1]>=min(b,at) and b>ext[0][0]
                held.append(dict(note=n,required=min(b,at),original=b))
            sign.update(extension=ext,held=held,arrival=exact(at,path['destination']))
        signs.append(sign)
    return signs

def crossings(p,notes):
    """Separate actual common contacts from the commitments declared in a sign."""
    ends=[]
    for c in p['cadential']['cadences']:
        a,b=p['structure'][c['approach']],p['structure'][c['arrival']]
        t=round(960*b['t'])
        held=[note for note in notes if note[3]==2 and note[0]<t<note[1]
              and note[2] in a['voicing'] and note[2] in b['voicing']]
        ends.append(dict(index=c['arrival'],kind=c['kind'],at=t,third=c['third'],contacts=held))
    special=[]
    for a,b in zip(p['structure'],p['structure'][1:]):
        if a['text']!='763':continue
        t=round(960*b['t'])
        expected=b['b']%12
        matches=[n for n in notes if n[3]==2 and n[2]%12==expected and
                 n[0]<t<n[1] and n[2] in a['voicing'] and n[2] in b['voicing']]
        special.append(dict(at=t,contacts=matches))
    return ends,special

def realize(task):
    q=task['config']
    try:
        p=reader.chains(**q)
    except reader.NoReading as e:
        return dict(reject=str(e),stages=[r.get('stage') for r in e.args[1]])
    raw=reader.verified24(p)
    decoded=keyaudit.decode(raw)
    notes,tempo,ppq=decoded
    assert ppq==960 and keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert p['seed']==q['seed'] and p['instrument']==q['instrument'] and p['round024']['school']==q['school']
    assert notes==sorted((round(r['on']*ppq),round(r['end']*ppq),r['m'],
                         0 if r['bass'] else 1 if r['hand']=='L' else 2) for r in p['actions'])
    out=dict(midi=hash_bytes(raw),contacts=digest(notes),clock=digest(tempo),
             left=digest([n for n in notes if n[3]!=2]),upper=digest([n for n in notes if n[3]==2]),
             score=digest([(s['t'],s['d'],s['b'],s['text']) for s in p['structure']]),
             assignments=digest(p['fingering']['assignments']),registration=digest(p['registration']),
             count=len(notes))
    try:
        joins=mr09.verify(p,decoded)
        out['signs']=obligations(p,notes)
        assert len(joins)==sum('extension' in s for s in out['signs'])
    except (KeyError,ValueError,AssertionError) as e:
        tb=e.__traceback__
        while tb.tb_next:tb=tb.tb_next
        out['fault']=dict(error=repr(e),source=Path(tb.tb_frame.f_code.co_filename).name,line=tb.tb_lineno)
    out['cadences'],out['sevenths']=crossings(p,notes)
    out['repairs']=sum(len(r.get(key,[])) for r in p['voicelines'] for key in ('earlier15','lifts15'))
    out['geometry']=dict(notes=notes,tempo=tempo,assignments=p['fingering']['assignments'])
    return out

def main():
    args=argparse.ArgumentParser()
    args.add_argument('player',type=Path,nargs='?',default=BASE)
    args.add_argument('--summary-only',action='store_true')
    args=args.parse_args()
    tasks=list(requests())
    assert len(tasks)==len({digest(r['config']) for r in tasks})==288
    player=args.player.resolve()
    info=setup(player,tasks)
    name=info['checkpoint'][:12]
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/(name+'.jsonl')
    if not args.summary_only:
        with path.open('wb') as stream:
            stream.write(encode(info)+b'\n')
            counts=Counter()
            for i,t in enumerate(tasks,1):
                result=realize(t)
                stream.write(encode(dict(**t,result=result))+b'\n')
                counts['declined']+='reject' in result
                counts['faults']+='fault' in result
                counts['signs']+=len(result.get('signs',[]))
                counts['paths']+=sum('extension' in s for s in result.get('signs',[]))
                if i%24==0:
                    stream.flush()
                    print(name,i,t['design'],dict(counts),flush=True)
    header,*rows=map(json.loads,path.read_bytes().splitlines())
    assert header==info and len(rows)==len(tasks)
    assert all(t==dict(design=r['design'],config=r['config']) for t,r in zip(tasks,rows))
    sys.path.insert(0,str(HERE))
    from audit34 import report
    report(HERE,OUT,name,dict(info,observations=file(path)),rows)

if __name__=='__main__':main()

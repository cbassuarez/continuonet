"""Reproduce R037 labels with the single natural-tie eligibility extension."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from hashlib import sha256
import ast,json,os,re,runpy,sys

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'pretrain'
LOCAL=ROOT/'local/round038/learning'
PLAYER=ROOT/'local/round036/player-cda27cae649a'
TEACHER=BASE/'round037/settled/check.py'
CHECK=BASE/'round035/panel.py'
LOCK={'round028/frozen.json':'30d2116f8686127803b78bfc7177e98c546b568567d79b1a411830e3af516d8a',
      'round035/transfer/panel.json':'9b33154f27121ba284a8898546abf90b8acab0512e07e37d6d650c178c659651',
      'round037/settled/check.py':'744295cc188dab1ef5818131b376d73182fd5d4498b6699081e535917bc54e74',
      'round035/panel.py':'ec3966416cc28972bffc2639b74c9c9c04d1768fecb92350944c74525bfdc246'}
NEW=(38041,38043,38047,38053)

def sha(path):return sha256(path.read_bytes()).hexdigest()
def encode(d):return json.dumps(d,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()

def contour(text):
    def midi(t):
        a,b=re.match(r'([A-G])([#b]?)',t).groups()
        return [0,2,4,5,7,9,11]['CDEFGAB'.index(a)]+{'':0,'#':1,'b':-1}[b]
    pc=list(map(midi,text.replace('|',' ').split()))
    return '.'.join(str((k-pc[0])%12) for k in pc)

def tasks():
    out=[]
    for src,rows in [('28',json.loads((BASE/'round028/frozen.json').read_bytes())['test']),
                     ('35',json.loads((BASE/'round035/transfer/panel.json').read_bytes()))]:
        grouped={}
        for r in rows:
            grouped.setdefault((r['design'],r['degree'],r['cfg']['instrument']),[]).append(r)
        for key,items in grouped.items():
            name=src+'-'+key[0]
            split='test' if name in {'28-Bm','28-Fm','35-Dm-4/4','35-Fm-4/4'} else (
                   'calibration' if name in {'28-Am','35-Dm-3/4'} else 'train')
            for k in range(len(items)+len(NEW)):
                v=items[k%len(items)]
                q=v['cfg'].copy()
                if k>=len(items):q['seed']=NEW[k-len(items)]
                out.append(dict(cfg=q,design=name,degree=v['degree'],shape=contour(q['text']),split=split))
    assert len({encode(item['cfg']) for item in out})==len(out)==384
    shapes={}
    for v in out:assert shapes.setdefault(v['shape'],v['split'])==v['split']
    return out

def init():
    global teacher,inspect_panel
    teacher=SimpleNamespace(**runpy.run_path(str(TEACHER)))
    # Load only inspect, avoiding any of the older player setup or intervention routines.
    fn,=[r for r in ast.parse(CHECK.read_text()).body if isinstance(r,ast.FunctionDef) and r.name=='inspect']
    env=dict(h=SimpleNamespace(replay=SimpleNamespace(hash_bytes=teacher.digest)))
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(CHECK),'exec'),env)
    inspect_panel=env['inspect']
    sys.path.insert(0,str(PLAYER))
    os.chdir(PLAYER)
    import reader
    assert Path(reader.__file__).parent==PLAYER

def original(p,i,raw):
    a,b=p['structure'][i-1:i+1]
    m,=[k for k in a['voicing'] if k%12==b['b']%12]
    t=round(b['t']*960)
    assert m in b['voicing'] and any(x<t<y and k==m and h==2 for x,y,k,h in raw[0])
    ground=p['round024'].get('ground28',{})
    if p['voicelines'][i-1].get('reserved28')==m and i-1 in ground.get('held',()):
        return teacher.original(p,i,raw)
    # An inspection overlay supplies the two provenance fields read at the reservation gate.
    # Never mutate the reading. All physical verification uses its actual records.
    voices=list(p['voicelines'])
    voices[i-1]=dict(voices[i-1],reserved28=m)
    trace=dict(p['round024'],ground28=dict(ground,held=[i-1]))
    return teacher.original(dict(p,voicelines=voices,round024=trace),i,raw)

def label(p,g,role,sign,raw):
    import assess10,keyaudit,substitution15
    q,proposal=teacher.propose(p,g,role,sign)
    row=dict(role=role,sign=sign,proposal=proposal,y=0)
    orig=(*teacher.ticks(g.moving[role]),g.moving[role]['m'],2)
    midi=assess10.encode(q)
    decoded=keyaudit.decode(midi)
    try:
        teacher.need(keyaudit.scan(*decoded)['passed'],'key audit')
        f,h=teacher.pin(q,orig,proposal,decoded)
        teacher.need(h==f+sign,'wrong finger direction')
        teacher.validate(p,q,g,orig,proposal,raw,midi)
        teacher.need(substitution15.verify(*decoded,q['fingering']['assignments']),'assignment')
    except teacher.Decline as e:row['reason']=str(e)
    except (ValueError,AssertionError) as e:row['reason']='native '+type(e).__name__+' '+str(e)[:95]
    else:row.update(y=1,verified=teacher.digest(midi))
    return row

def trial(item):
    import reader,keyaudit
    r=dict(**item,slots=[])
    try:p=reader.chains(**item['cfg'])
    except reader.NoReading as e:return dict(r,decline=str(e)[:450])
    data=reader.verified36(p)
    raw=keyaudit.decode(data)
    status=inspect_panel(p,item)
    r.update(midi=status['midi'],correct=status['correct'],earlier=p['round024'].get('ground28',{}).get('earlier',False))
    if status['correct']!=item['cfg']['passes']:
        return dict(r,incomplete=status['joins'])
    r['assignments']=[a for a in p['fingering']['assignments'] if a['track']==2]
    for test in status['joins']:
        i=test['slot']+1
        slot=dict(i=i,reserved='reserved28' in p['voicelines'][i-1],routes=[],excluded=[])
        r['slots'].append(slot)
        try:g=original(p,i,raw)
        except teacher.Decline as e:
            slot['decline']=str(e)
            continue
        slot['grip']=dict(t=g.t,z=g.z,scale=g.scale,held=g.held['m'],
                          fingers=[(*teacher.ticks(g.moving[k]),g.moving[k]['m']) for k in (3,5)])
        for role in (5,3):
            for sign in (-1,1):
                try:slot['routes'].append(label(p,g,role,sign,raw))
                except teacher.Decline as e:slot['excluded'].append(str(e))
    assert reader.verified36(p)==data
    return r

def main():
    assert __debug__ and all(sha(BASE/key)==v for key,v in LOCK.items())
    archive=sha(PLAYER.with_suffix('.zip'))
    assert archive=='1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6'
    manifest=PLAYER/'r036/manifest.json'
    assert sha(manifest)=='88a8436f0fa14ea7307d7c2110e26196c87476a2aa0b23147017de40a07188fb'
    assert all(sha(PLAYER/key)==v for key,v in json.loads(manifest.read_bytes())['files'].items())
    LOCAL.mkdir(exist_ok=True,parents=True)
    batch=tasks()
    pins=dict(inputs=LOCK,archive=archive,script=sha(Path(__file__)),plan=sha(HERE/'PLAN.md'),
              requests=sha256(encode(batch)).hexdigest(),shapes={r['design']:[r['shape'],r['split']] for r in batch})
    (HERE/'split.json').write_text(json.dumps(pins,indent=1,sort_keys=True)+'\n')
    print(pins['shapes'],flush=True)
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool,(LOCAL/'labels.jsonl').open('wb') as f:
        for i,row in enumerate(pool.map(trial,batch),1):
            f.write(encode(row)+b'\n')
            if i%12==0:
                f.flush()
                print(i,'of',len(batch),flush=True)

if __name__=='__main__':main()

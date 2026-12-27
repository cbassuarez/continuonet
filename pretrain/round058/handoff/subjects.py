"""Fixed-score, single-seed continuation subjects and ordinary R056 baseline."""
from contextlib import nullcontext
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import sys,os,json,traceback,zipfile,math
from types import SimpleNamespace
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round058/handoff'
PRE=ROOT/'pretrain'
sys.path.insert(0,str(ROOT))
from pretrain.round048.guard import check as guard
def digest(data):return sha256(data).hexdigest()
def pin(path,h):
    raw=path.read_bytes()
    assert digest(raw)==h,path
    return raw
def load(p,h):return json.loads(pin(PRE/p,h))
def init(version):
    assert sys.dont_write_bytecode and __debug__
    spec=load('round058/candidate.json','82cbef83457e45c16576ba4a61da8339bacac6dc5a33c455c778b92ab2edf470')
    path=ROOT/'local'/('round0'+version)/(spec['source'] if version=='58' else 'player-67eddc763680')
    ziphash=spec['after_sha256' if version=='58' else 'parent']
    pin(path.with_suffix('.zip'),ziphash)
    idx='r0'+version+'/manifest.json'
    with zipfile.ZipFile(path.with_suffix('.zip')) as z:
        meta=json.loads(z.read(idx))
        assert set(z.namelist())==set(meta['files'])|{idx}
        for k in z.namelist():
            assert z.read(k)==(path/k).read_bytes()
            if k!=idx:assert digest(z.read(k))==meta['files'][k]
    assert digest(json.dumps(meta['files'],sort_keys=True).encode())==meta['sha256']
    if version=='58':assert meta['parent_zip']==spec['parent'] and meta['sha256']==spec['checkpoint']
    pin(PRE/'round048/guard/check.py','c3f4b2ef8cd74c59cfb3193dc6849659ea04a4a0d342f52f4497d38c71de1fe2')
    pin(PRE/'round048/contact/panel.json','16c4c012279bf204ed911965fc434f1b99c9b2545b812d9b81fc470351f4e8e7')
    OUT.mkdir(parents=True,exist_ok=True)
    os.chdir(path)
    sys.path.insert(0,str(path))
    import play,reader,keyaudit,substitution15
    from r024 import ledger24
    from r024.strokes import strokes24
    from r029 import join29
    for m in (reader,keyaudit,substitution15,ledger24,strokes24,join29):
        assert Path(m.__file__).is_relative_to(path)
        setattr(guard,m.__name__.split('.')[-1],m)
    assert reader.chains is getattr(reader,'round0'+version)
    # Recompute R053 timing from the MIDI with the reference log2 rounded to 36 binary places.
    guard.math=SimpleNamespace(log2=lambda x: round(math.log2(x)*2**36)/2**36)
    return ziphash

def suites():
    panel=load('round057/transfer/panel.json','4c5b084f5b436c1ccfcc587628f7c9c8b9bd86b026fa97a525818a3c021cf795')
    directed=load('round054/trials/panel.json','4db3d728bb86b6d4f5e8b44882e8cde0616a233860e447f126f2f6d8555681e0')
    rises=load('round052/transfer/panel.json','8c55603da3c6de841920fa229fe2d95192c59b7dfd64e64d7c559112df9d1fa8')
    for k,m,i in [guard.FRESH,guard.HELD,guard.QUICK]:
        yield k,guard.CONFIG[k],False,i,m
    yield 'bass813',dict(text='C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2',key='C',meter=4,bpm=70,
        seed=813,school='continuo',instrument='harpsichord'),False,2,'pince'
    for i in (8,22):yield 'roll'+str(i),directed[i]['jobs']['single'],False,0,'alternate'
    for j,k in ((46,0),(66,3)):yield 'rise'+str(j),rises[j]['cfg'],False,k,'alternate'
    for i,r in enumerate(panel):
        yield 'fresh'+str(i),r['whole'],True,r['width'],'alternate'

def requests():
    for label,cfg,fixed,i,kind in suites():
        yield label,cfg,fixed,'empty',None,i,kind
        if label in ('fresh0','fresh3','fresh12','fresh14','fresh18','fresh23'):
            yield label,cfg,fixed,'cut',i,i,kind
            yield label,dict(cfg,passes=1),fixed,'return',None,i,kind
        if kind in ('crush','held_up','pince'):
            yield label,cfg,fixed,'cut',i,i,kind
            yield label,cfg,fixed,'after',i+1,i,kind
            yield label,cfg,fixed,'return',None,i,kind

def choose(cfg,fixed,request,**ask):
    import reader,play
    prior=deepcopy(request)
    count=cfg.get('passes',1)*len(cfg['text'].replace('|',' ').split())+len(cfg.get('finish','').split())
    real=play.perform
    def force(*a,**kw):return real(*a,**dict(kw,clock33=[750000]*count))
    with patch.object(play,'perform',force) if fixed else nullcontext():
        p=reader.chains(**deepcopy(cfg),continuation=request,**ask)
    assert request==prior and p['seed']==cfg['seed'] and guard.scope()==((None,None),None,False,None,False)
    if fixed:assert all(x['mpb']==750000 for x in p['trajectory'])
    return p

def inspect(p,request):
    import keyaudit,mr09,reader
    from r024 import ledger24
    from r044 import back44
    from r029 import join29
    try:
        sha,tempo=guard.heard(p)
    except ValueError as exc:
        # Preview-only faults are immaterial if all obligations in the retained prefix hold.
        if not request.get('keep') or str(exc) != 'Incomplete retained seventh':raise
        join29.complete(p,join29.sevenths(p,request['keep']),p['fingering']['assignments'])
        data=reader.verified48(p)
        sha,tempo=digest(data),keyaudit.decode(data)[1]
    
    data=getattr(reader,'verified58',reader.verified56)(p)
    assert mr09.verify(p,keyaudit.decode(data))==p['mr09']['joined']
    # The R048 helper only uses the following event to delimit its no-edit path.
    b=guard.token(p,0,None,request,tempo)
    t=p['round024']
    assert sha==t['sha256']
    marks=[m for m in sorted(back44.motions(p)) if not request.get('keep') or p['structure'][m[1]]['event']<request['keep']]
    assert all(back44.physical(p,m) for m in marks)
    perf=t.get('performance54',{})
    return dict(midi=sha,hands=ledger24.fingerprint(p['fingering']['assignments']),token=guard.packet(p)['digest'],
        actions=ledger24.fingerprint(p['actions']),clock=ledger24.fingerprint(tempo),marks=len(marks),
        pause=t['join29']['pause_ms'],history=ledger24.fingerprint(b['history30']),rise=bool(p.get('strokes24',{}).get('automatic52') or t.get('prior52',{}).get('automatic52')),
        roll=perf.get('roll',{}).get('mode'),link=bool(perf.get('link')),ending=perf.get('ending',{}).get('mode'))

def baseline():
    seal=init('56')
    records={};prior=None
    for label,cfg,fixed,stage,keep,i,kind in requests():
        name=label+'/'+stage
        request=dict(keep=keep,after=prior if stage=='return' else None)
        try:
            assert stage!='return' or prior
            p=choose(cfg,fixed,request)
            if stage=='cut':prior=guard.packet(p)
            row=records[name]=inspect(p,request)
            print(name,row['rise'],row['roll'],row['ending'],row['pause'],flush=True)
        except Exception:
            if stage=='cut':prior=None
            err=traceback.format_exc()
            records[name]=dict(error=err)
            print(name,err,flush=True)
    (OUT/'r056.json').write_text(json.dumps(dict(archive=seal,cases=records),indent=1)+'\n')
if __name__=='__main__':baseline()

"""Single-worker feasibility screen using the R051 player's guards on real original jobs."""
from pathlib import Path
from hashlib import sha256
import json,sys,os,gzip,pickle
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round051'
OUT=L/'performed'
SEAL=L/'player-1a7ca55fea43'
PIN='d94ec6fc4371d3237cf9d22108861b58743d94188c12ea4fbb020bec197bed80'
PANEL=D.parent/'transfer/panel.json'
SEEDS=range(517901,517981)
A,B=json.loads(PANEL.read_bytes())[53]['jobs']
CUT=dict(keep=12)

def sha(path):return sha256(path.read_bytes()).hexdigest()
def start():
    global reader,keyaudit,mr09,substitution15,ledger24,strokes24,contact29,measured30,commit31,mem,upper48
    assert __debug__ and sys.dont_write_bytecode and sha(SEAL.with_suffix('.zip'))==PIN
    assert sha(PANEL)=='169adad3be00016c92a45c953c822b178b581e9c377657d018402053106b69e4'
    assert sha(D/'PLAN.md')=='0ac46cb97e2907627bd0c3d4c0197b6fc1d5ab82b1b8f6ee775aec12e8e0b325'
    for f,h in json.loads((SEAL/'r051/manifest.json').read_bytes())['files'].items():assert sha(SEAL/f)==h
    assert B['seed']==511915
    OUT.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(SEAL));os.chdir(SEAL)
    import reader,keyaudit,mr09,substitution15
    from r024 import ledger24
    from r024.strokes import strokes24
    from r029.contact import contact29
    from r030 import measured30
    from r031 import commit31
    from r042 import memory42 as mem
    from r048 import upper48

def hand(p):return p['round024']['join29']['after']
def physical(p):return hand(p)['body']['physical']
def history(p):return measured30.checked(hand(p)['body'])
def midi(p):return p['round024']['sha256']
def verify(p):
    decoded=keyaudit.decode(reader.verified51(p))
    assert keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    assert contact29._valid(physical(p))
    assert ledger24.fingerprint(hand(p)['body'])==hand(p)['digest']
    return decoded

def check_change(p,q,i):
    left,right=hand(p)['body'],hand(q)['body']
    assert left['ground51']==right['ground51']==12
    assert dict(left,physical=right['physical'],history30=right['history30'])==right
    u,v=physical(p),physical(q)
    assert dict(u,rows=v['rows'])==v
    clock=keyaudit.clock(u['tempo'])
    at=clock(u['cut'])
    def tail(w):return [r for r in w['rows'] if at-clock(r['end'])<1100*960000]
    assert tail(u)==tail(v)
    def diff(w):
        return sorted(ledger24.canonical(r) for r in w['rows'] if not i*960<=r['tick']<(i+1)*960 or r['track']==0)
    assert diff(u)==diff(v)
    for t in (p,q):assert measured30.remember(t)==history(t)
    x,y=history(p),history(q)
    assert len(x)==len(y)==12 and x[i]['x'][1:]==y[i]['x'][1:] and x[i]['written']==y[i]['written']
    assert all(i==k or a==b for k,(a,b) in enumerate(zip(x,y)))
    return x[i]['x'][0]!=y[i]['x'][0]

def attempt(p,j):
    item=dict(local=j,before=history(p)[j]['x'][0]+.5,tried={})
    for mode in strokes24.MODES:
        if mode=='off':continue
        try:
            if j in mem.protected(p):raise strokes24.Decline('protected')
            strokes24._group(p,j,mode)
        except strokes24.Decline as e:
            item['tried'][mode]=str(e)
            continue
        with commit31.window(CUT,None):
            q=upper48.offer(p,dict(mode=mode,event=j),CUT,None)
        z=q['strokes24']
        if z['status']!='explicit':
            item['tried'][mode]=z['declines'][0]['reason']
            continue
        assert z['reference']==midi(p)
        verify(q)
        if not check_change(p,q,j):
            item['tried'][mode]='same flag'
            continue
        item['tried'][mode]='changed'
        item.update(mode=mode,sha=midi(q),digest=hand(q)['digest'])
        break
    return item

def run(extra):
    for k,seed in enumerate(SEEDS):
        file=OUT/f'{seed}.pkl.gz'
        raw=OUT/f'{seed}.json'
        if extra:
            row=json.loads(raw.read_bytes())
            if 'error' in row:continue
            assert sha(file)==row['snapshot']
            p=pickle.loads(gzip.decompress(file.read_bytes()))
            verify(p)
            rows=[]
            for j in range(5,10):
                item=attempt(p,j)
                if item.get('mode'):print('later',seed,j,item['mode'],item['before'],flush=True)
                rows.append(item)
            (OUT/f'extra-{seed}.json').write_text(json.dumps(rows))
            continue
        try:p=reader.chains(**dict(A,seed=seed,continuation=CUT))
        except reader.NoReading as e:row=dict(seed=seed,error=str(e)[:300])
        else:
            verify(p)
            assert p['round024']['join29']['keep']==12
            assert hand(p)['body']['ground51']==12
            file.write_bytes(gzip.compress(pickle.dumps(p,protocol=5),compresslevel=1))
            item=attempt(p,4)
            row=dict(seed=seed,primary=item,snapshot=sha(file),sha=midi(p),digest=hand(p)['digest'])
            if item.get('mode'):print('eligible',seed,item['mode'],item['before'],flush=True)
        if k%10==0:print(k,seed,flush=True)
        raw.write_text(json.dumps(row))
if __name__=='__main__':
    start()
    run('--extra' in sys.argv)

"""Serial calls within each of two isolated native R049 processes."""
import sys,os,json,traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parent))
from freeze50 import SITE,HERE,PRE,DEV,OUT,PLAYER,ARCHIVE,sha,filehash,lock,pins
sys.path[:0]=[str(PRE/'round043/transfer'),str(DEV)]
from capture import init,encode,fp
import sequence
LOCK='3359a2293bd1a2b2fc6d54331d5eeade252cea7b1d8772030dc5691d5d8e9e8b'
BRIDGE=sequence.bridge((SITE/'bridge.py').read_bytes())


def start():
    global reader,keyaudit,mr09,substitution15,play,bridge,join29
    init(PLAYER)
    import reader,keyaudit,substitution15,mr09,play
    from r029 import join29
    bridge={}
    exec(compile(BRIDGE,'bridge.py','exec'),bridge)


def forced(count):
    original=play.perform
    def perform(*args,**kw):
        return original(*args,**dict(kw,clock33=[750000]*count))
    return patch.object(play,'perform',perform)


def inspect(p,cfg,fixed):
    digest=reader.verified24(p)
    raw=keyaudit.decode(digest)
    notes,tempo,q=raw
    log=p['round024']
    assert sha(digest)==log['sha256'] and q==960 and keyaudit.scan(*raw)['passed']
    assert p['instrument']==cfg['instrument'] and cfg['seed']==p['seed']
    assert mr09.verify(p,raw)==p['mr09']['joined']
    rows=p['fingering']['assignments']
    assert substitution15.verify(*raw,rows)
    assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert notes==sorted((round(r['on']*q),round(r['end']*q),r['m'],0 if r['bass'] else
                  1 if r['hand']=='L' else 2) for r in p['actions'])
    if fixed:assert all(v==750000 for a,v in tempo) and all(r['mpb']==750000 for r in p['trajectory'])
    targets=join29.sevenths(p,None)
    def complete(i):
        try:join29.complete(p,{i:targets[i]},rows)
        except (AssertionError,ValueError) as e:return str(e) or type(e).__name__
        return True
    try:
        verdict=join29.judge(p,{},None,None)
        assert verdict['pause_ms']==verdict['edits']==0
        assert verdict['after']['body']['physical']['rows']==rows
        judge='accepted'
    except (AssertionError,ValueError) as e:judge=str(e) or type(e).__name__
    return dict(status='played',midi=sha(digest),tempo=tempo,rows=rows,registration=p['registration'],
          style=log['style'],prior=p['mr06']['style'],pulse=log.get('pulse33'),judge=judge,seed=p['seed'],
          by_join={i:complete(i) for i in targets},structure=p['structure'],
          notes=notes,lines=[{k:v for k,v in line.items() if k in ('action','rank','prior','keys','pulse33')}
               for line in p['voicelines']],sites=[[n['i'],n['m'],round(n['on']*q),round(n['end']*q),
               n['hand'],n['kind']] for n in p['actions']])


def one(route,wire,label):
    fixed=route in ('fixed','pulse')
    try:
        if route=='bridge':
            calls=[]
            original=reader.chains
            def observe(*args,**kw):
                record=dict(args=args,kw=kw)
                calls.append(record)
                p=original(*args,**kw)
                record['p']=p
                return p
            with patch.object(reader,'chains',observe):
                rendered=bridge['realize'](json.dumps(wire))
            record=json.loads(rendered)
            if 'error' in record:return dict(status='refused',record=record,calls=calls)
            p=calls[-1].pop('p')
            assert record['seed']==p['seed']==calls[-1]['kw']['seed']
            data=inspect(p,calls[-1]['kw'],False)
            assert data['midi']==record['sha256']
            return dict(data,calls=calls,render=record,wire=wire)
        cfg={k:v for k,v in wire.items() if k not in ('tries','silent')}
        cfg['style']=label
        if route=='pulse':cfg['upper']='dance'
        events=2*len(cfg['text'].replace('|',' ').split())+1
        with forced(events) if fixed else nullcontext():
            p=reader.chains(**cfg)
        assert p['round024']['style']==label
        return dict(inspect(p,cfg,fixed),config=cfg)
    except reader.NoReading as err:return dict(status='declined',reason=str(err)[:500])
    except Exception:return dict(status='error',reason=traceback.format_exc())


def task(req):
    pair,route=req
    row={k:pair[k] for k in ('id','meter','genres','instrument')}
    row.update(route=route,results=[one(route,wire,label) for label,wire in zip(pair['genres'],pair['fixed'],strict=True)])
    return row


def main():
    assert __debug__ and sys.dont_write_bytecode and filehash(PLAYER.with_suffix('.zip'))==ARCHIVE
    assert filehash(HERE/'lock.json')==LOCK
    manifest=json.loads((HERE/'lock.json').read_bytes())
    assert manifest['pins']==pins() and filehash(HERE/'wire.json')==manifest['wire']
    panel=json.loads((HERE/'wire.json').read_bytes())
    jobs=[(item,route) for item in panel for route in ('bridge','nominal','fixed','pulse')]
    out=[]
    OUT.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=2,initializer=start) as pool:
        for i,r in enumerate(pool.map(task,jobs)):
            out.append(r)
            bad=[z['reason'][-400:] for z in r['results'] if z['status']=='error']
            if bad and i<5:print('Error',r['route'],bad,flush=True)
            if (i+1)%8==0:print(i+1,len(jobs),flush=True)
            (OUT/('pair%03d.json'%i)).write_bytes(encode(r))
    raw=encode(dict(lock=LOCK,capture=filehash(Path(__file__)),bridge=sha(BRIDGE),rows=out))
    lock(OUT/'records.json',raw)
    print(sha(raw))


if __name__=='__main__':main()

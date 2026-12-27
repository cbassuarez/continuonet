"""Replay the complete screened job list on the pinned R046 reader."""
from pathlib import Path
from copy import deepcopy
import gzip,hashlib,json,os,pickle,sys

for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round047/contact'
PLAYER=ROOT/'local/round046/player-6c38808a3485'
ARCHIVE='c72976bf240740682c77b42135452cd0d49a6e0e303481c51f882e0519324769'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def install():
    assert __debug__ and sys.dont_write_bytecode
    assert sha(PLAYER.with_suffix('.zip').read_bytes())==ARCHIVE
    doc=json.loads((PLAYER/'r046/manifest.json').read_bytes())
    assert sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert PLAYER.name=='player-'+doc['sha256'][:12]
    for name,pin in doc['files'].items():assert sha((PLAYER/name).read_bytes())==pin
    os.chdir(PLAYER)
    sys.path[:0]=[str(PLAYER),str(PRE)]
    import reader
    assert Path(reader.__file__).parent==PLAYER
    OUT.mkdir(exist_ok=True,parents=True)


def jobs():
    from round045 import inventory
    assert sha(Path(inventory.__file__).read_bytes())=='384d14ad0f074e18459e6a893a7049262fd65908bbab5303d6ab5483c050e445'
    sys.path.insert(0,str(PLAYER))
    import figures
    from r024.voices import voices24
    from r024.bank import safe24
    def screen(p):
        tr=p['round024']
        assert tr['mode'] in ('cadence','reference') and not tr['remembered']['request']
        assert not ('strokes24' in tr or 'pince' in tr)
        protected={i for a,b,*_ in p['counterpoint']['required_motion'] for i in (a,b)}
        protected.update(i for a,*_ in voices24._obligations(p['structure']) for i in (a,a+1))
        targets={r['event'] for r in tr['details']['approaches']}
        protected.update(i for i,s in enumerate(p['structure'])
                         if s['event'] in targets or s['event']+1 in targets)
        slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
        assert len(slots)==len(p['structure'])
        for i,s in enumerate(slots):
            if s.part:continue
            e=s.event
            assert p['structure'][i]['event']==e
            if p['instrument']!='harpsichord':reason='instrument'
            elif e in (0,len(p['bass'])-1):reason='boundary'
            elif i in protected:reason='obligation'
            elif i in tr['omit']:reason='suppressed'
            else:
                _,reason=safe24.opportunity(p,e,s,lambda *args:None)
            role=next((label for d,label in ((0,'arrival'),(1,'approach'),(2,'earlier'))
                       if e+d in targets),'other')
            yield e,role,reason or 'screened'
    out=[]
    for item in inventory.pairs():
        options={e:r for e,r,t in screen(item['final']) if t=='screened'}
        if options:
            out.append(dict(panel=item['panel'],index=item['index'],cfg=item['cfg'],sites=options,
                            previous=item['final']['round024']['sha256']))
    assert len(out)==39 and sum(len(c['sites']) for c in out)==67
    return out


def key(row):
    return f"{row['panel']}-{row['index']:02d}"


def attempt(fn):
    import reader
    try:
        p=fn()
        reader.verified46(p)
        return p
    except (ValueError,AssertionError) as err:
        return dict(refusal=type(err).__name__+': '+str(err)[:900])


def capture(worker,workers):
    install()
    import reader
    from r024.bank import turn24
    for job in jobs()[worker::workers]:
        k=key(job)
        dst=OUT/(k+'.pkl.gz')
        cfg=job['cfg']
        print('start',k,list(job['sites']),flush=True)
        base=attempt(lambda:reader.chains(**deepcopy(cfg)))
        job['ordinary']=base
        job['actual']={}
        job['planned']={}
        for e in job['sites']:
            actual=attempt(lambda:reader.chains(**deepcopy(cfg),pince={'event':e}))
            planned=attempt(lambda:turn24.apply(deepcopy(base),event=e)) if 'refusal' not in base else base
            job['actual'][e]=actual
            job['planned'][e]=planned
            for arm,p in [('actual',actual),('planned',planned)]:
                val=p.get('round024',{}).get('pince',{}).get('status',p.get('refusal'))
                if val!='explicit':print(k,e,arm,val,flush=True)
        raw=gzip.compress(pickle.dumps(job,protocol=5),compresslevel=1,mtime=0)
        if dst.exists():
            previous=dst.read_bytes()
            assert sha(previous)==dst.with_suffix('.sha').read_text()
            assert pickle.loads(gzip.decompress(previous))==job
        else:
            dst.write_bytes(raw)
            dst.with_suffix('.sha').write_text(sha(raw))
        print('done',k,flush=True)


if __name__=='__main__':
    capture(*map(int,sys.argv[1:]))

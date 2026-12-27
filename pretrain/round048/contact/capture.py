"""One native whole reading and seven independent arms on each route."""
from copy import deepcopy
from pathlib import Path
import pickle,gzip,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import install,sha,HERE,LOCAL
PIN='16c4c012279bf204ed911965fc434f1b99c9b2545b812d9b81fc470351f4e8e7'
MODES=('off','held_up','held_down','crush','passing','alternate','redistribute')

def jobs():
    raw=(HERE/'panel.json').read_bytes()
    assert sha(raw)==PIN
    return json.loads(raw)

def assess(fn):
    import reader
    try:
        q=fn()
        reader.verified47(q)
        return q
    except Exception as exc:
        return dict(error=type(exc).__name__,reason=str(exc)[:500])

def path(row):
    return LOCAL/(row['id']+'.pkl.gz')

def load(row):
    p=path(row)
    raw=p.read_bytes()
    assert sha(raw)==p.with_suffix('.sha').read_text()
    result=pickle.loads(gzip.decompress(raw))
    assert result['job']==row
    return result

def capture(index,n):
    install()
    import reader
    from r024.strokes import strokes24
    from r024.ledger24 import fingerprint
    assert strokes24.MODES==MODES
    for row in jobs()[index::n]:
        cfg=row['cfg']
        source=assess(lambda:reader.chains(**deepcopy(cfg)))
        key=fingerprint(source)
        out=dict(job=row,base=source,public={},direct={})
        for mode in MODES:
            out['public'][mode]=assess(lambda:reader.chains(**deepcopy(cfg),stroke={'mode':mode}))
            out['direct'][mode]=source if 'error' in source else assess(lambda:strokes24.apply(deepcopy(source),mode))
        assert key==fingerprint(source)
        dest=path(row)
        if dest.exists():assert load(row)==out
        else:
            data=gzip.compress(pickle.dumps(out,protocol=5),compresslevel=1,mtime=0)
            dest.write_bytes(data)
            dest.with_suffix('.sha').write_text(sha(data))
        def state(p):
            if 'error' in p:return 'E'
            return {'explicit':'+','declined':'-','off':'0'}[p['strokes24']['status']]
        print(row['id'],'same off',source.get('round024',{}).get('sha256')==out['public']['off'].get('round024',{}).get('sha256'),
              *[''.join(map(state,out[arm].values())) for arm in ('public','direct')],flush=True)
if __name__=='__main__':capture(*map(int,sys.argv[1:]))

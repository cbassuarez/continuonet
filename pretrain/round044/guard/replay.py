"""Regression controls for interventions, previous obligations, history and study options."""
from pathlib import Path
from unittest.mock import patch
import sys,json,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inputs as f
from audit import reset


def controls():
    assert f.sha(f.REF.read_bytes())=='9eddc3b89cc65f2d8c1b31758a9d3dc597bef01dcb3bc8b06d9bafd4dd8d56e7'
    base=f.load(f.REF)
    assert base['script']==f.sha(Path(f.__file__).read_bytes())
    for name,opts in f.options():
        yield 'explicit-'+name,[opts],[base['records'][name]]
    subset=('fault-420117','fault-420113','fault-420130','stream-32','stream-39')
    for name,cfg in f.prior.cases():
        if name in subset or name.startswith('prior-') or name in f.prior.PUBLIC:
            yield name,cfg,f.GUARDS[name]['rows']


def check(name,configs,ref):
    import reader
    native=f.prior.proof.request
    hooks=f.oldguard.hooks()
    def call(cfg,prior):
        reset()
        p,v=native(cfg,prior)
        reset()
        assert hooks==f.oldguard.hooks()
        assert 'back44' not in p['round024']
        assert reader.verified44(p)
        return p,v
    with patch.object(f.prior.proof,'request',call):
        rows=f.prior.chain(name,configs)
    assert len(rows)==len(ref)
    changed=[sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k)) for a,b in zip(rows,ref)]
    assert not any(changed),changed
    return dict(jobs=len(rows),evidence=f.sha(json.dumps(rows,sort_keys=True).encode()),midi=rows[-1]['midi'],
                ranks=sum(r['resolved'] for r in rows),retained=sum(r['retained'] for r in rows),
                decision=rows[-1]['decision'],mode=rows[-1]['mode'])


def main(player):
    seal=f.enter(player)
    out=dict(seal=seal,script=f.sha(Path(__file__).read_bytes()),reference=f.sha(f.REF.read_bytes()),
             jobs=0,errors={},rows={})
    path=f.HERE/(seal[:12]+'-replay.json')
    for name,cfg,ref in controls():
        try:
            result=check(name,cfg,ref)
            out['rows'][name]=result
            out['jobs']+=result['jobs']
            print(name,result['jobs'],flush=True)
        except Exception:
            out['errors'][name]=traceback.format_exc()
            print(name,out['errors'][name],flush=True)
        path.write_text(json.dumps(out,indent=1)+'\n')
    print(out['jobs'],list(out['errors']))
    assert not out['errors']


if __name__=='__main__':main(sys.argv[1])

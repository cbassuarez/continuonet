"""Source-only intervention over the real decisions module in this isolated process."""
from contextlib import contextmanager
from unittest.mock import patch
from pathlib import Path
import inspect,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import plain168


def integrated(src):
    for old,new in (
        ('    if graph is not None:graph.extend((sequences,edges,alphas[0]))\n',''),
        ('    return path[::-1]\n','    from r168 import plain168\n'
         '    return plain168.condition(sl,home,path[::-1],sequences,edges,alphas[0],graph,rng)\n'),
    ):
        if src.count(old)!=1:raise ValueError('Expected one insertion point '+old)
        src=src.replace(old,new)
    return src


@contextmanager
def intervention(mode):
    import decisions as dc
    if mode in ('literal','local','full'):
        import literal168,reader
        if mode=='local':
            with intervention('condition') as _:
                strict=dc.grip_path
            old_grip=dc.grip_path
            def choose(*a,**kw):
                return (strict if literal168._literal.get() else old_grip)(*a,**kw)
            with patch.object(dc,'grip_path',choose),patch.object(reader,'chains',literal168.rehearse(reader.chains)):
                yield
            return
        old=dc.vocabulary
        def filtered(s,home,*args,**kwargs):
            vs=literal168.restrict(s,home,old(s,home,*args,**kwargs))
            if not vs:raise ValueError('No compatible grip for '+str(s))
            if mode=='full' and literal168._literal.get() and plain168.eligible(s,home):
                complete=tuple(v for v in vs if s.degrees[5] in {m%12 for m in v})
                if complete:return complete
            return vs
        with patch.object(dc,'vocabulary',filtered),patch.object(reader,'chains',literal168.rehearse(reader.chains)):
            yield
        return
    if mode=='raw':
        old=dc.vocabulary
        def plain(s,home,*a,**kw):
            vs=old(s,home,*a,**kw)
            if plain168.eligible(s,home):
                vs=tuple(v for v in vs if plain168.legal(s,v))
                if not vs:raise ValueError('No compatible grip for '+str(s))
            return vs
        with patch.object(dc,'vocabulary',plain):yield
        return
    if mode!='condition':raise ValueError(mode)
    src=integrated(inspect.getsource(dc.grip_path)).replace('    from r168 import plain168\n','')
    env=dict(vars(dc),plain168=plain168)
    exec(compile(src,'decisions.py','exec'),env)
    with patch.object(dc,'grip_path',env['grip_path']):yield

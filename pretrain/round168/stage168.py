"""Portable source splice for the owner of the numbered build. No packaging or server."""
from pathlib import Path
D=Path(__file__).resolve().parent

def stage(p,edit):
    (p/'r168').mkdir(exist_ok=True)
    (p/'r168/plain168.py').write_bytes((D/'plain168.py').read_bytes())
    edit(p/'reader.py','@notation73.shared\n',
        'from r168 import plain168\n\n@plain168.rehearse\n@notation73.shared\n')
    edit(p/'decisions.py','    if graph is not None:graph.extend((sequences,edges,alphas[0]))\n','')
    edit(p/'decisions.py','    return path[::-1]\n',
        """    from r168 import plain168
    if plain168.active():
        return plain168.condition(sl,home,path[::-1],sequences,edges,alphas[0],graph,rng)
    if graph is not None:graph.extend((sequences,edges,alphas[0]))
    return path[::-1]
""")


def overlay(v,run,folder):
    """Verify the original zip and files, then overlay only the three proposed source files."""
    import json,sys,os
    spec=json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())
    player=D.parents[1]/'local'/('round'+v)/spec['source']
    run.pan.check(player.with_suffix('.zip'),spec['after_sha256'])
    manifest=json.loads((player/('r'+v)/'manifest.json').read_bytes())
    assert manifest['sha256']==run.pan.fp(manifest['files']) and manifest['sha256'].startswith(player.name[7:])
    for name,h in manifest['files'].items():run.pan.check(player/name,h)
    tmp=folder/('overlay-'+v)
    tmp.mkdir(exist_ok=True)
    for f in ('reader.py','decisions.py'):(tmp/f).write_bytes((player/f).read_bytes())
    def edit(path,a,b):
        text=path.read_text()
        if text.count(a)!=1:raise ValueError('Missing splice or ambiguous source '+a)
        path.write_text(text.replace(a,b))
    stage(tmp,edit)
    os.chdir(player)
    sys.path[:0]=[str(tmp),str(player)]
    import reader,decisions
    from r168 import plain168
    assert Path(reader.__file__).parent==Path(decisions.__file__).parent==tmp
    assert Path(plain168.__file__)==tmp/'r168/plain168.py'
    return spec

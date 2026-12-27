"""Freeze exposed diagnostic cases before capture."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import PRE,HERE,original,sha

def pinned(rel,digest):
    raw=(PRE/rel).read_bytes()
    assert sha(raw)==digest
    return json.loads(raw)

def panel():
    table=pinned('round040/transfer/panel.json','d1d99753ce5e131353ea96f828b742ea571babd0533f10b7a8990ad28310d90e')
    for i in (10,14,41,44,47,77,120,124):
        yield 'r046-'+str(i),table[i]['cfg']
    for name in ['round028-72','round028-73','round028-76','round028-81','round035-25','round035-76',
                 'round038-08','round038-34','round039-17','round039-24','round039-57','round039-65']:
        yield 'r047-'+name,original(name)
    qs=pinned('round025/returns/echo_results.json','176ea25b6334de62c4462942b4c8513cd46742d6b9bb23d69248d29d2921d4d4')
    for seed in (25133,25121):
        for name in ('steps','long'):
            yield f'memory-{name}-{seed}',dict(qs['prompts'][name],seed=seed)
    assert sha((PRE/'round024/strokes/panel.py').read_bytes())=='e7724f1c56ffec836610173b6843f48467d079b21b14c371c07a49a7d3864e6c'
    sys.path.insert(0,str(PRE))
    from round024.strokes import panel as strokes
    for name in strokes.STUDIES:
        for seed,board in [(24934,'harpsichord'),(24932,'organ')]:
            cfg=strokes.config(name,seed,board)
            del cfg['study']
            yield 'r024-'+name+'-'+board,cfg
    for seed,board in [(24934,'harpsichord'),(24932,'organ')]:
        yield 'reference-'+board,strokes.config('carry',seed,board)
    cues=pinned('round030/cues/frozen.json','2149706f8201cfaa2beb2ef51c0ff062855dda4f83a0bf37280e3f8728254a5e')['cases']
    for i in (2,13,24,37,48,67,72,85):
        yield f'r030-{i}-{cues[i]["design"]}',cues[i]['cfg']

if __name__=='__main__':
    rows=[dict(id=k,cfg=v) for k,v in panel()]
    assert len(rows)==len(set(r['id'] for r in rows))==46
    raw=(json.dumps(rows,separators=(',',':'))+'\n').encode()
    path=HERE/'panel.json'
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    print(sha(raw))

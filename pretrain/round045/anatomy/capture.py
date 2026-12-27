"""Enrich only already exposed delivered rows. Re-exec for a clean sealed import."""
from pathlib import Path
from hashlib import sha256
import json
import os
import sys

for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
OUT=LOCAL/'round045/anatomy'
READER={42:'9dbbd899f0ff',43:'5e8929a885f9',44:'c54b40fc27ad'}
PINS={
 'unseen':('6129829e8137b300684583fb8e16ab73bc5662e3f80dc10166ab45084ef15cf0',
           '23e89117e01312c25d4b586afef4b952b4f37433bc8cd04103d38e0d693c2c50',
           'd52a8fdbc3e77a5332c0ca3598d2dd3ef46f2a4aa805a79c88d06591f5cbbea6'),
 'transfer':('a6ea95c6c400ae78b7a44fd9b8afee07f958a896472d79d02026ee5c8c0ee0fa',
             '5274c6a4e195947ecb8774303fa909e138cd655c10cc71e85369bb7f499129d4',
             '4b5e3e21d56cecb01151c155a727f66174defde664feb60fbd84ecaa1c5d159b')}
NAMES={n:'player-'+s for n,s in READER.items()}


def sha(b):
    return sha256(b).hexdigest()


def read(path,pin):
    b=path.read_bytes()
    assert sha(b)==pin,path
    return json.loads(b)


def encode(o):
    return json.dumps(o,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()


def panels():
    for name,pins in PINS.items():
        folder='round043' if name=='transfer' else 'round044'
        src=ROOT/'pretrain'/folder/name
        data={}
        for n,pin in zip(READER,pins,strict=True):
            fname='posthoc-r043' if name=='unseen' and n==43 else NAMES[n]
            p=LOCAL/('round044' if n==44 else folder)/name/(fname+'.json')
            group=read(p,pin)
            if isinstance(group,dict):
                meta=read(src/'frozen.json',group['frozen'])
                jobs=read(src/'panel.json',meta['panel'])
                assert sha((LOCAL/f'round0{n}'/(NAMES[n]+'.zip')).read_bytes())==group['archive']
                group=group['results']
            data[n]={r['index']:r for r in group}
        assert set(data[42])==set(data[44])==set(range(len(jobs)))
        for i,job in enumerate(jobs):
            if data[42][i]['midi']==data[44][i]['midi']:
                assert data[42][i]['rows']==data[44][i]['rows']
                if i in data[43]:
                    assert data[42][i]['midi']==data[43][i]['midi']
                continue
            yield (name,i,job,{n:v[i] for n,v in data.items()})


def install(n):
    player=LOCAL/f'round0{n}'/NAMES[n]
    meta=json.loads((player/f'r0{n}/manifest.json').read_bytes())
    assert sha(encode(meta['files']))==meta['sha256'] and meta['sha256'].startswith(READER[n])
    for k,v in meta['files'].items():
        assert sha((player/k).read_bytes())==v
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    return reader


def record(n):
    engine=install(n)
    out={}
    for panel,i,job,versions in panels():
        row=versions[n]
        p=engine.chains(**job['cfg'])
        assert sha(engine.verified24(p))==row['midi']
        assert encode(p['fingering']['assignments'])==encode(row['rows'])
        assert encode(p['structure'])==encode(row['structure'])
        import keyaudit
        notes,tempo,ppq=keyaudit.decode(engine.verified24(p))
        assert ppq==960 and encode(tempo)==encode(row['tempo'])
        assert notes==sorted((round(960*a['on']),round(960*a['end']),a['m'],
                              0 if a['bass'] else 2 if a['hand']=='R' else 1)
                             for a in p['actions'])
        if not out:print(n,p['voicelines'][8].keys(),flush=True)
        out[f'{panel}-{i}']=dict(midi=row['midi'],actions=p['actions'],voices=p['voicelines'],
                                  omit=p['round024']['omit'])
        print(n,panel,i,flush=True)
    assert len(out)==15
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/f'labels{n}.json').write_bytes(encode(out))


if __name__=='__main__':
    assert sys.dont_write_bytecode and __debug__
    version=int(sys.argv[1]) if len(sys.argv)>1 else 42
    record(version)
    if version<44:
        os.execv(sys.executable,[sys.executable,'-IB',str(Path(__file__).resolve()),str(version+1)])

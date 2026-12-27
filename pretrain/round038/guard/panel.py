"""Serial, isolated source and candidate captures. Writes only to local/round038/guard."""
from hashlib import sha256
from pathlib import Path
import gzip, json, os, runpy, sys

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
if not __debug__:
    raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round038/guard'
R36=ROOT/'local/round036/player-cda27cae649a'
R37=ROOT/'pretrain/round037/settled/check.py'


def sha(x):
    return sha256(x).hexdigest()


def encode(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()


def write(path,record):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(encode(record),compresslevel=2,mtime=0))


def read(path):
    def restore(obj):
        if obj and all(x.isdigit() for x in obj):
            return {int(k):v for k,v in obj.items()}
        return obj
    return json.loads(gzip.decompress(path.read_bytes()),object_hook=restore)


def sources():
    assert sha(R37.read_bytes())=='744295cc188dab1ef5818131b376d73182fd5d4498b6699081e535917bc54e74'
    settled=runpy.run_path(str(R37))
    raw=(ROOT/'local/round037/settled/trials.json').read_bytes()
    assert sha(raw)=='f9358269ced5d2e22fe6682667ca3c649a87a47152bd58e456ffa1785a6d1ab1'
    records=json.loads(raw)
    lookup={(r['panel'],r['index'],r['slot']):r for r in records['rows']}
    out=[]
    for cfg,saved,items in settled['sources']():
        name,k=saved['group'],saved['index']
        tests=[]
        for item in items:
            slot=item['slot']
            row=lookup.pop((name,k,slot))
            options=[a for a in row['attempts'] if 'midi' in a and a['fingers'][1]-a['fingers'][0]==a['sign']]
            tests.append(dict(group='panel',slot=slot,options=options,prior=row['prior']))
        out.append(dict(name=f'{name}-{k}',config=cfg,tests=tests,source=saved))
    tests=[t for j in out for t in j['tests']]
    assert len(out)==45 and len(tests)==76 and not lookup
    assert sum(bool(t['options']) for t in tests)==42 and sum(len(t['options']) for t in tests)==72
    pilots=json.loads((ROOT/'pretrain/round028/frozen.json').read_bytes())['pilot']
    for k in (0,1,8,9):
        cfg=pilots[k]['cfg']
        assert cfg['key']=='Cm' and cfg['seed']==71102
        out.append(dict(name=f'Cm-{k}',config=cfg,tests=[dict(group='Cm',slot=i) for i in (3,7,11)]))
    fresh=next(j for j in out if j['name']=='fresh-25')
    cfg=fresh['config']
    fresh['tests'].extend(dict(group='protected',slot=i) for i in (0,3,10))
    for name,opts in [('light',dict(light=[4])),('omit',dict(rh_options=dict(omit=[4]))),('off',dict(florid=0))]:
        out.append(dict(name=name,config=dict(cfg,**opts),tests=[dict(group='protected',slot=4)]))
    return out


def enter(player):
    ident=player.name.split('-')[1]
    version=player.parent.name[-3:]
    path=player/f'r{version}/manifest.json'
    manifest=json.loads(path.read_bytes())
    assert manifest['sha256'].startswith(ident)
    for file,want in manifest['files'].items():
        assert sha((player/file).read_bytes())==want,file
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    return dict(sha=manifest['sha256'],zip=sha(player.with_suffix('.zip').read_bytes()),manifest=sha(path.read_bytes()))


def capture(player,ordinary):
    jobs=sources()
    pin=enter(player)
    import reader,assess10,keyaudit
    reports={}
    for j,job in enumerate(jobs):
        cfg=job['config']
        name=job['name']
        tests=[dict(slot=None)] if ordinary else job['tests'][:]
        if not ordinary and name=='fresh-25':
            tests.append(dict(slot=None))
        for spec in tests:
            slot=spec['slot']
            path=OUT/player.name/(name+f'.{slot}.gz')
            try:
                p=reader.chains(**cfg,**({} if slot is None else dict(answer=slot)))
            except reader.NoReading as exc:
                record=dict(error='NoReading',message=exc.args)
            except Exception as exc:
                record=dict(error=type(exc).__name__,message=str(exc))
            else:
                data=assess10.encode(p)
                if ordinary and 'source' in job:
                    src=job['source']
                    assert sha(data)==src['reading']['midi']
                    assert sha(encode(p['fingering']['assignments']))==src['full']
                if ordinary:
                    assert reader.verified36(p)==data
                record=dict(piece=p,midi=data.hex())
            write(path,record)
            reports[path.name]=sha(path.read_bytes())
            if 'error' in record:
                print(name,slot,record['error'],str(record['message'])[:130],flush=True)
        if (j+1)%10==0:
            print(player.name,j+1,'jobs',len(reports),'takes',flush=True)
    write(OUT/player.name/'index.gz',dict(pin=pin,spec=sha(encode(jobs)),records=reports))
    print(player.name,'captured',len(reports),'takes',flush=True)


if __name__=='__main__':
    player=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else R36
    capture(player,player==R36)

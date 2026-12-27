"""Read both sealed releases, compare transport bytes in RAM and emit aggregate JSON."""
import argparse
import ast
from collections import Counter
from copy import copy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import zipfile
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SITE=ROOT.parent/'cbassuarez.github.io'
R008=SITE/'public/labs/continuonet/player.zip'
R052=ROOT/'local/round052/player-1b2a8b9c5ff3.zip'
PINS=('1db03ce80c5d94d5602e846010b8ab3be66b2eb5ebf87982d95d3fef430c4db1',
      'd55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf')
MANIFEST='r052/manifest.json'
SEAL='1b2a8b9c5ff365e130c173dfd7f357f60e95899e64d7e6f5b9415363ee8bceef'


def digest(data):
    return sha256(data).hexdigest()


def inspect(path,pin):
    raw=path.read_bytes()
    assert digest(raw)==pin
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        infos=z.infolist()
        items={}
        for info in infos:
            name=info.filename
            assert not (name.startswith(('/','.')) or '..' in Path(name).parts or '\\' in name)
            assert not info.is_dir() and not stat.S_ISLNK(info.external_attr>>16)
            assert not (info.flag_bits&1) and name not in items and name!='bridge.py'
            items[name]=z.read(info)
    stats=dict(bytes=len(raw),sha256=pin,members=len(items),inflated=sum(map(len,items.values())),
               types=Counter(Path(k).suffix for k in items),
               host_paths=[k for k,v in items.items() if re.search(rb'/Users/|/home/|file://',v)])
    return raw,infos,items,stats


def loader(items):
    """Mirror only wanted() from the pinned checkout. Never execute its build."""
    source=(SITE/'scripts/build-continuo.py').read_bytes()
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='wanted')
    assert ast.unparse(fn.body[-1])==("return name in EXTRA or (p.parent == Path('player') and p.suffix == '.py') or p.parent == Path('player/models')")
    extras=next(n.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='EXTRA')
    names={s.removeprefix('player/') for s in ast.literal_eval(extras)}
    names.update(k for k in items if Path(k).parent==Path('models') or '/' not in k and k.endswith('.py'))
    lost=set(items)-names
    return dict(build_script=digest(source),omitted=len(lost),omitted_python=sum(k.endswith('.py') for k in lost),
        examples=sorted(lost.intersection({'r052/roll52.py','exercises.json',MANIFEST,'r025/opening/touch25.py'})))


def equivalent(raw,infos,items):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and z.namelist()==list(items)
        for source,result in zip(infos,z.infolist(),strict=True):
            assert (source.CRC,source.file_size,source.date_time,source.external_attr)==(
                result.CRC,result.file_size,result.date_time,result.external_attr)
            assert z.read(result)==items[result.filename]


def size(raw,baseline):
    return dict(bytes=len(raw),saving=baseline-len(raw),sha256=digest(raw))


def test(full):
    _,_,prior,released=inspect(R008,PINS[0])
    original,infos,items,current=inspect(R052,PINS[1])
    expected=json.loads(items[MANIFEST])
    listed={k:digest(v) for k,v in items.items() if k!=MANIFEST}
    assert listed==expected['files']
    assert digest(json.dumps(listed,sort_keys=True).encode())==expected['sha256']==SEAL
    assert expected['entry']=='reader.round052' and expected['status']=='research'
    assert all((R052.with_suffix('')/k).read_bytes()==v for k,v in items.items())
    assert all(n in items for n in ('ACoRD-LICENSE.txt','README.md','SOURCES.md','exercises.json',
              'PERIOD-CREDITS.json','BAR-CREDITS.json','ANSWER-CREDITS.json','REENTRY-CREDITS.json',
              'RUN-MR06.md','studies/repeats/tavern/LICENSE'))
    assert b'no approval for public release' in items['README.md']
    assert len(json.loads(items['exercises.json']))==6
    report=dict(R008=released,R052=dict(current,manifest=SEAL),
        comparison=dict(added=len(set(items)-set(prior)),removed=sorted(set(prior)-set(items)),
            identical=sum(items[k]==prior[k] for k in items.keys()&prior.keys()),
            changed=sorted(k for k in items.keys()&prior.keys() if items[k]!=prior[k])),
        site_build=loader(items),compression={},zlib=zlib.ZLIB_RUNTIME_VERSION)
    def repack(label,level):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for info in infos:
                name=info.filename
                q=level[name] if isinstance(level,dict) else level
                z.writestr(copy(info),items[name],compress_type=zipfile.ZIP_DEFLATED if q else zipfile.ZIP_STORED,
                           compresslevel=q)
        raw=buf.getvalue()
        equivalent(raw,infos,items)
        report['compression'][label]=size(raw,len(original))
        return raw
    assert repack('deflate6',6)==original
    repack('deflate9',9)
    if full:
        def cost(data,level):
            compressor=zlib.compressobj(level,zlib.DEFLATED,-15)
            return len(compressor.compress(data)+compressor.flush())
        repack('best_per_entry',{k:min(range(1,10),key=lambda q:cost(v,q)) for k,v in items.items()})
        plain=repack('stored',0)
        brotli=shutil.which('brotli')
        if not brotli:raise RuntimeError('--full requires the brotli executable')
        def pipe(args,data):
            return subprocess.run([brotli,*args,'-c'],input=data,capture_output=True,check=True).stdout
        report['brotli']=subprocess.check_output([brotli,'--version'],text=True).strip()
        variants=report['external_encoding']={}
        for base,label in ((original,'original'),(plain,'stored')):
            for q in (6,11) if label=='original' else (6,9,11):
                data=pipe(['-q',str(q)],base)
                check=pipe(['-d'],data)
                assert check==base
                equivalent(check,infos,items)
                variants[f'{label}_br{q}']=dict(size(data,len(original)),decoded=len(check))
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=='__main__':
    if not __debug__ or not sys.dont_write_bytecode:raise SystemExit('Run with -IB and assertions enabled')
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--full',action='store_true',help='Include slower per-entry and HTTP encoding checks')
    test(cmd.parse_args().full)

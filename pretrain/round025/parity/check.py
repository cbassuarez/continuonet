"""Single-threaded direct parity and ordinary bridge replay on two sealed archives."""
import argparse
from collections import Counter
from hashlib import sha256
import gc
import gzip
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=ROOT/'local/round024/player-5ac06f1b0ab5'
INDEX=OLD.parent/('ledger-'+OLD.name)
VALID=ROOT/'local/round023/validation'
BASE=ROOT/'pretrain/round024'
BRIDGE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet/bridge.py'
PIN='eb15073f70240e9854148bc2e1d12b3d3cf308281dba4bc39ab5de2baed9056b'
FILES={
    'ledger':(INDEX/'index.json','8aea4bd8c1f80b7aae9da28cb861707335c7fd1528decbb14214876ae65d53a6'),
    'requests':(VALID/'50e43788b5e3-full-modes.json','6c791cb88aed786be1b7b6ab3f919229d0b2271f8328169450a79981b934bb1c'),
    'palette':(VALID/'50e43788b5e3-palette.json','c523030f5032b1c7f31a1a356ac1799820312a28881b9a80b9b7a9bf3c889bb0'),
    'record':(BASE/'checks.json','43db72ffb6c1ecbb8d4eef8e2ba21af21b5c35cad21130051a0e09685b5c7b21'),
    'prior':(BASE/'bridge.json','399120231719759fc3598109f43bd3e6951bf319412b1a39fc3de5f9dc611a52'),
    'repertoire':(BASE/'audit.py','347c3120743cf492a5cd0c2d2906774f7978241cf899cb51c029e52423cf2743'),
    'bridge':(BRIDGE,'28be51686cae6023cebb21f7822f6516610686de816a8305076689cc49c74b25')}


def hash_bytes(raw):
    return sha256(raw).hexdigest()


def digest(value):
    return hash_bytes(json.dumps(value,sort_keys=True,allow_nan=False).encode())


def source(name):
    path,pin=FILES[name]
    raw=path.read_bytes()
    assert hash_bytes(raw)==pin, name
    return raw


def read(name):
    return json.loads(source(name))


def player(path,version):
    global reader,record,keyaudit
    root=path.with_suffix('')
    zip_path=root.with_suffix('.zip')
    archive=hash_bytes(zip_path.read_bytes())
    if version==24:
        assert archive==PIN
    filename='r0'+str(version)+'/manifest.json'
    with ZipFile(zip_path) as z:
        header=json.loads(z.read(filename))
        names=set(z.namelist())
        assert names==set(header['files'])|{filename} and len(names)==len(z.infolist())
        assert digest(header['files'])==header['sha256']
        assert root.name=='player-'+header['sha256'][:12]
        assert header['entry']=='reader.round0'+str(version)
        if version==25:
            assert header['parent_zip']==PIN
        if version==26:
            assert header['parent_zip']=='f2a3478e876e45a165e5bbf1b3862e4f565a643198040ede7bc0d4fbf058b13f'
        if version>=27:
            parent={33:31,36:34,38:36}.get(version,version-1)  # R032, R035 and R037 were measurements
            previous=ROOT/f'pretrain/round{parent:03}/checks.json'
            assert header['parent_zip']==json.loads(previous.read_bytes())['archive']
        existing={f.relative_to(root).as_posix() for f in root.rglob('*')
                  if f.is_file() and '__pycache__' not in f.parts}
        assert existing==names
        for name in names:
            assert z.read(name)==(root/name).read_bytes(),name
            if name!=filename:
                assert hash_bytes(z.read(name))==header['files'][name],name
    os.chdir(root)
    sys.path.insert(0,str(root))
    import reader,record,keyaudit
    assert Path(reader.__file__).parent==root
    assert reader.chains is reader.continuo is reader.round023 is reader.round024
    if version>=25:
        assert reader.chains is reader.round025 and reader.verified25 is reader.verified24 is reader.verified23
    for v in range(26,version+1):
        if v in (32,35,37):continue  # measurement only
        assert reader.chains is getattr(reader,f'round{v:03}')
        assert reader.verified25 is getattr(reader,f'verified{v}')
    return dict(model=header['sha256'],archive=archive,members=len(names))


def requests():
    archive=read('ledger')
    bank=read('requests')['rows']
    fixture=read('palette')['rows']
    assert archive['summary']==read('record')
    assert archive['summary']['source']==FILES['requests'][1]
    assert archive['summary']['archive']==read('prior')['archive']==PIN
    assert read('prior')['bridge']==FILES['bridge'][1]
    assert len(bank)==175 and len(fixture)==45
    namespace={'__file__':str(FILES['repertoire'][0]),'__name__':'reference_repertoire'}
    exec(compile(source('repertoire'),'audit.py','exec'),namespace)
    extra=[dict(label=k,config=v,tries=1,panel='repertoire') for k,v in namespace['repertoire']()]
    assert len(extra)==10
    rows=[]
    for case,row in zip(bank+extra,archive['rows'],strict=True):
        assert (case['panel'],case['label'])==(row['panel'],row['name'])
        assert row['seed']==case['config']['seed']+len(row['declined'])
        assert row['seed']<case['config']['seed']+case['tries']
        assert hash_bytes(gzip.decompress((INDEX/(row['ledger']+'.json.gz')).read_bytes()))==row['ledger']
        rows.append((case,row))
    return rows,fixture


def trim():
    # Isolate pure caches within this private interpreter, never while solving.
    if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)<118:
        return
    root=str(Path.cwd())
    for mod in list(sys.modules.values()):
        if not str(getattr(mod,'__file__','')).startswith(root):
            continue
        for obj in tuple(vars(mod).values()):
            if hasattr(obj,'cache_info') and hasattr(obj,'cache_clear') and obj.cache_info().currsize>2:
                obj.cache_clear()
    gc.collect()


def stable(row):
    # Ledger serialization is independently specified by the pinned records.
    return json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False,
                      default=lambda v:v.item()).encode()


def direct(cases,version=25):
    failures=[]
    declines=[]
    answers=[]
    totals=Counter()
    for i,(case,expected) in enumerate(cases):
        panel='requests' if i<175 else 'repertoire'
        label=case['label']
        cfg=case['config']
        refused=[]
        issues=[]
        trim()
        try:
            p=None
            for delta in range(case['tries']):
                seed=cfg['seed']+delta
                try:
                    p=reader.round025(**dict(cfg,seed=seed))
                    break
                except reader.NoReading as err:
                    refusal=[entry['stage'] for entry in err.args[1]]
                    refused.append(refusal)
                    declines.append(dict(index=i,name=label,seed=seed,stages=refusal))
            if refused!=expected['declined']:
                issues.append(dict(declines=refused,expected=expected['declined']))
            if p is None:
                issues.append('no response')
            else:
                midi=reader.verified25(p)
                doc=reader.performance(p)
                payload=stable(doc)
                trace=p['round024']
                observed=dict(seed=p['seed'],sha256=hash_bytes(midi),ledger=hash_bytes(payload),
                              mode=trace['mode'],clauses=doc['summary']['clauses'],events=len(doc['events']),
                              slots=len(doc['slots']),contacts=len(doc['contacts']),
                              seconds=record.clock(p)[1](p['length']))
                if 'coverage24' in trace:
                    observed['coverage']=trace['coverage24']['suppressed']
                if expected.get('selected') is not None:
                    observed['selected']=trace['details']['selected']
                for k,v in observed.items():
                    if v!=expected.get(k):
                        issues.append(dict(field=k,actual=v,expected=expected.get(k)))
                if trace['model']!='R0'+str(version) or trace['sha256']!=observed['sha256']:
                    issues.append('incorrect model or digest')
                if {'opening25','bar25','anticipate25','echo25','binds26'} & trace.keys():
                    issues.append('opt-in branch in default response')
                baseline=gzip.decompress((INDEX/(expected['ledger']+'.json.gz')).read_bytes())
                if payload!=baseline:
                    old=json.loads(baseline)
                    issues.append(dict(changed_ledger_fields=[k for k in set(old)|set(doc)
                                       if stable(old.get(k))!=stable(doc.get(k))]))
                else:
                    totals[panel+'_ledgers']+=1
                if observed['sha256']==expected['sha256']:
                    totals[panel+'_midi']+=1
                notes,tempo,q=keyaudit.decode(midi)
                actual=sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts'])
                if q!=960 or actual!=notes or list(tempo)!=list(doc['tempo']):
                    issues.append('ledger vs actual performance')
                if not keyaudit.scan(notes,tempo,q)['passed']:
                    issues.append('key scan')
                totals[panel+'_contacts']+=len(notes)
                answers.append((panel,p['seed'],observed['sha256'],observed['ledger']))
        except Exception as exc:
            issues.append(repr(exc)[:420])
        if issues:
            failures.append(dict(index=i,panel=case['panel'],name=label,issues=issues))
            if len(failures)<=3:
                print('direct discrepancy',i,label,issues,flush=True)
        else:
            totals[panel]+=1
        if (i+1)%40==0:
            print('direct',i+1,len(failures),'discrepancies',flush=True)
    for group in ('requests','all'):
        selected=[a for a in answers if group=='all' or a[0]==group]
        totals[group+'_distinct_midi']=len({a[2] for a in selected})
        totals[group+'_distinct_ledgers']=len({a[3] for a in selected})
    return dict(totals=totals,declines=declines,failures=failures,ordered_digest=digest(answers))


def bridge_cases(cases,palette):
    for case,row in cases[:175]:
        cfg=dict(case['config'],tries=case['tries'],**case['post_edits'])
        cfg.setdefault('school','continuo')
        yield 'requests',case['label'],cfg,row
    for item in palette:
        yield item['group'],item['label'],item['config'],item


def adapter(cases,palette,reference=None):
    source_script=source('bridge')
    bridge={}
    exec(compile(source_script,'bridge.py','exec'),bridge)
    assert bridge['reader'] is reader
    results=[]
    failures=[]
    counts=Counter()
    rejections=[]
    for i,(group,label,cfg,expected) in enumerate(bridge_cases(cases,palette)):
        trim()
        issues=[]
        try:
            flags=bridge['readable'](cfg['text']+' '+(cfg.get('finish') or ''),cfg['key'])
            if not all(flags) or flags!=expected.get('flags',flags):
                issues.append('readability')
            if group=='requests' and expected['declined']:
                for delta,stages in enumerate(expected['declined']):
                    failed_cfg=dict(cfg,tries=1,seed=cfg['seed']+delta)
                    refusal=json.loads(bridge['realize'](json.dumps(failed_cfg)))
                    if 'error' not in refusal or any(stage not in refusal['error'] for stage in stages):
                        issues.append(dict(initial_failure=refusal.get('error','unexpected success')))
                    rejections.append((i,failed_cfg['seed'],digest(refusal)))
            answer=json.loads(bridge['realize'](json.dumps(cfg)))
            if 'error' in answer:
                issues.append(answer['error'])
            elif answer['seed']!=expected['seed'] or answer['sha256']!=expected.get('midi',expected.get('sha256')):
                issues.append(dict(seed=answer['seed'],midi=answer['sha256']))
            elif group=='requests':
                if len(answer['bass'])!=expected['events'] or abs(answer['length']-expected['seconds'])>=1e-6:
                    issues.append('bass count or time')
            elif digest(answer['notes'])!=expected['schedule']:
                issues.append('palette schedule')
            results.append(digest(answer))
            if reference is not None and reference['responses'][i]!=results[-1]:
                issues.append('complete bridge response changed')
        except Exception as exc:
            results.append('failed')
            issues.append(repr(exc)[:420])
        if issues:
            failures.append(dict(index=i,group=group,name=label,issues=issues))
            if len(failures)<=3:
                print('adapter discrepancy',i,label,issues,flush=True)
        else:
            counts[group]+=1
        if (i+1)%50==0:
            print('R024' if reference is None else 'candidate','adapter',i+1,len(failures),'discrepancies',flush=True)
    invalid=dict(palette[0]['config'],text='C3*1 G2:22*2 C3:53*1')
    flags=bridge['readable'](invalid['text'],invalid['key'])
    invalid_message=json.loads(bridge['realize'](json.dumps(invalid)))
    if flags!=[True,False,True] or 'error' not in invalid_message or invalid_message.get('note')!=1:
        failures.append(dict(name='malformed figure',issues=['wrong invalid location']))
    if reference is not None:
        if digest(rejections)!=digest(reference['first_failures']):
            failures.append(dict(name='rejections',issues=['different failure payloads']))
        if invalid_message!=reference['invalid']:
            failures.append(dict(name='invalid',issues=['different malformed response']))
    return dict(counts=counts,responses=results,first_failures=rejections,
                invalid=invalid_message,failures=failures,ordered_digest=digest(results))


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--reference-only',action='store_true')
    args=parser.parse_args()
    path=args.path.resolve()
    cases,palette=requests()
    if args.reference_only:
        assert path.parent.parent==HERE
        expected=player(OLD,24)
        original=adapter(cases,palette)
        assert not original['failures'],original['failures'][:2]
        path.write_text(json.dumps(dict(player=expected,bridge=original)))
        return
    with TemporaryDirectory(dir=HERE) as tmp:
        probe=Path(tmp)/'reference.json'
        subprocess.run([sys.executable,'-IB',str(Path(__file__).resolve()),str(probe),'--reference-only'],check=True)
        baseline=json.loads(probe.read_bytes())
    header,=path.glob('r[0-9][0-9][0-9]/manifest.json')
    version=int(header.parent.name[1:])
    assert version>=25
    current=player(path,version)
    report=direct(cases,version)
    bridge=adapter(cases,palette,baseline['bridge'])
    reference=baseline['bridge']
    passed=(not report['failures'] and not bridge['failures']
            and bridge['ordered_digest']==reference['ordered_digest'])
    del bridge['responses']
    result=dict(parent=baseline['player'],player=current,pins={k:v for k,(_,v) in FILES.items()},
                direct=report,bridge=bridge,reference_schedule_digest=reference['ordered_digest'],
                panels=Counter(c['panel'] for c,_ in cases),passed=passed)
    output=HERE/'metrics.json' if version==25 else ROOT/f'pretrain/round{version:03}/parity.json'
    output.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print('passed',passed,report['totals'],bridge['counts'],'peak MiB',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024))
    if not passed:
        raise SystemExit(1)


if __name__=='__main__':
    main()

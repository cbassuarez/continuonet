"""Conservative census of stored and exercised arrays. See README.md for units."""
from collections import Counter,defaultdict
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from zipfile import ZipFile
for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
STORE=LOCAL/'round026/scale'
PLAYER=LOCAL/'round025/player-1acd560c21ab'
PACKS={
    'R008':('pretrain/round-008/Continuo-R008-HELD-Events.zip','40ed871c597d8b014d075719028a16922a9d6665721fb384d8e748561c40a88c'),
    'R021':('pretrain/round-021/trial','6d2cc87be84c66127218b596386f36708fb59702078397af644493c74f96b752'),
    'R022':('round022/player-a950d858826f.zip','b1d9b6dda143f8e8ac8183665faa03d292332cb9fc175dd624dd66fa7d76c5b0'),
    'R023':('round023/player-50e43788b5e3.zip','716a9f3652bb97977a10d01b4540038c418a8b127e1dbacf40d9d0ac4cb247ac'),
    'R024':('round024/player-5ac06f1b0ab5.zip','eb15073f70240e9854148bc2e1d12b3d3cf308281dba4bc39ab5de2baed9056b'),
    'R025':('round025/player-1acd560c21ab.zip','f2a3478e876e45a165e5bbf1b3862e4f565a643198040ede7bc0d4fbf058b13f')}
PANELS=('ordinary','modes','audition')


def digest(b):
    return sha256(b).hexdigest()


def table(name,data):
    (HERE/name).write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n')


def members(version):
    source,pin=PACKS[version]
    path=LOCAL/source
    if path.is_dir():
        parts={x.relative_to(path).as_posix():x.read_bytes() for x in path.rglob('*')
               if x.is_file() and '__pycache__' not in x.parts}
        assert digest(json.dumps({n:digest(b) for n,b in parts.items()},sort_keys=True).encode())==pin
        return parts,None
    assert digest(path.read_bytes())==pin,path
    with ZipFile(path) as z:
        parts={n.removeprefix('Continuo-R008-HELD-Events/'):z.read(n) for n in z.namelist()}
        assert len(parts)==len(z.infolist())
    return parts,path.stat().st_size


def numbers(x):
    if isinstance(x,np.ndarray):
        return int(x.size) if x.dtype.kind in 'iuf' else 0
    if isinstance(x,(list,tuple,dict)):
        return sum(numbers(v) for v in (x.values() if isinstance(x,dict) else x))
    return int(type(x) in (int,float))


def select(x,path):
    if not path:
        yield '',x
        return
    head,*rest=path.split('.',1)
    ids=(x if isinstance(x,dict) else range(len(x))) if head=='*' else [head]
    for key in ids:
        child=x[key] if isinstance(x,dict) else x[int(key)]
        for suffix,v in select(child,rest[0] if rest else ''):
            yield str(key)+('.'+suffix if suffix else ''),v


def seen(trace,filename,rule):
    if not rule or filename not in trace['files']:
        return False
    for point in rule.split(';'):
        address,_,value=point.partition('=')
        module,line=address.rsplit(':',1)
        if int(line) not in trace['lines'].get(module+'.py',[]):
            return False
        if value and value not in trace['branches'].get(address,[]):
            return False
    return True


def schema():
    """Each field is individually addressable. No general walk over arbitrary metadata."""
    registry=defaultdict(list)
    def add(name,paths,rule='',kind='fit'):
        filename=(name if '/' in name else 'models/'+name).removeprefix('./')
        if not filename.endswith('.npz'):
            filename+='.json'
        for path in paths.split() or ['']:
            registry[filename].append((path,rule,kind))
    # NPZ arrays. Normalization statistics and codebooks are separate.
    add('history.npz','*','history:37;history:38;history:41;history:42')
    add('profiles.npz','bias logmix','play:462;play:476')
    add('profiles.npz','center','play:471','prototype')
    add('profiles.npz','mu sd','play:451','normalization')
    add('profiles.npz','prior','','lookup')
    add('actions','center','history:17','prototype')
    add('actions','mu sd','history:16','normalization')
    for key in ('gesture','touch','phrase','strand'):
        add('reinforced.npz',key,'play:362='+key)
        add('full.npz',key)
    for n in ('dense.npz','recall.npz','studies/repeats/tavern/dense.npz','variation.npz'):
        add(n,'*')
    for key in ('live','constant'):
        add('studies/repeats/tavern/context9.npz',key,'performer9:27=tuned;performer9:88;choice9:56')
    add('studies/repeats/tavern/context9.npz','prefix_free')
    add('studies/repeats/tavern/context9.npz','means tails','','lookup')
    add('update9.npz','delta','performer9:35;performer9:84;choice9:56')
    add('calibration9','mix bias','performer9:88','calibration')
    add('pulse9','weights','pulse9:65')
    add('rhythm','pulse baseline','rhythm:129;rhythm:130')
    add('decoration9','coefficients','decoration9:195')
    add('results/pitch','coef','pitch:188')
    add('results/pitch','alternatives.*.coef')
    add('evidence10','models.*.*')
    add('support10','coefficients.*')
    add('figura10','beta','figura10:236')
    add('weave10','delta','poly10:19;voice11:370')
    for name,flag in [('interaction11','False'),('late11','True')]:
        add(name,'weights.*.0','interaction11:121='+flag+' True')
        add(name,'weights.*.1','interaction11:121='+flag+' False')
    add('player11','delta','voice11:23;voice13:110')
    add('cadence11','arrival','cadence11:117')
    add('cadence11','paired','cadence11:119')
    add('cadence11','approach','cadence11:150')
    add('ornament11','play kind','ornament11:50;ornament11:51')
    for key in ('upper','lower','trill','line','turn'):
        add('ornament11','lengths.'+key,'ornament11:89='+key,'lookup')
    for key in ('pair','run'):
        add('gait12',key+'.w '+key+'.beta','gait12:256='+key)
    add('gait12','release.w release.beta','gait12:288')
    for i in range(3):
        add('meter12','matrices.'+str(i),'meter12:109='+str(i))
    add('space12','','space12:52')
    add('tempo12','0')
    add('tempo12','1 2','tempo12:79')
    add('breath13','heads.0 heads.1 heads.2')
    add('breath13','heads.3','breath13:109')
    add('feather13','rate profile','feather13:161;feather13:162')
    add('inflect13','matrix','inflect13:110')
    add('route14','beta','route14:118')
    add('route14','start')
    add('beats14','*.weights')
    for group in ('acoustic','midi'):
        add('beats15',group+'.weights','beats15:149='+group+';beats14:41')
    for model,rule in [('policy12','voice13:107'),('policy13','voice13:98'),
                       ('policy14','voice14:37'),('policy15','voice15:136'),('sixth19','sixth19:59')]:
        add(model,'weights',rule)
    for name in ('opportunity','signs'):
        for mode in ('static','recent','full'):
            add(name+'20',mode,'choice20:55='+name+' '+mode)
    for key in ('gap','continue','short'):
        for mode in ('static','prefix','recent','full'):
            rule='pulse20:55='+mode if key=='short' else 'pulse20:40='+key+' '+mode
            add('pulse20',key+'_'+mode,rule)
    add('continuation','fits.*.coefficients')
    add('texture','heads.*.written.w heads.*.played.w')
    add('chains23','fits.*.theta')
    add('return24','fits.*.*.beta prior.*.beta')
    add('bar26','local')
    add('answer27','selected.w clock.w plain.w')
    for key in ('clock','score','current','recent','independent','memory','habit','shuffle'):
        add('boundary28',key+'.weights','boundary28:127='+key)
    add('carrier33','weights')
    add('carrier33','center scale','','normalization')
    add('./timing','curve','micro:83')
    add('./positions','meter line figure','priority:121')
    add('./balance07','weights','mr09:189')
    add('./markings','weights')
    add('period_lines','pitch activity rhythm pulse_base','','lookup')
    add('./rules09','layers.*.*.tables','','lookup')
    for name in ('adapted','frozen','clock'):
        add('r022/cadence/weights','models.'+name+'.*','r022/cadence/policy:64='+name+';r022/cadence/policy:45')
    add('r022/gesture/gesture22','model.choice model.timing','r022/gesture/gesture22:45;r022/gesture/gesture22:52')
    move='r022/movement/weights/'
    for file,width in [('current.int8.npz',22),('recent.npz',44)]:
        rule='r022/movement/movement22:185='+str(width)
        add(move+file,'W b',rule)
        add(move+file,'mean scale',rule,'normalization')
    add(move+'current.int8.npz','q_W q_b','r022/movement/movement22:185=22','calibration')
    add('r023/practice/practice23','weights')
    for name in ('lower','lower_clock','transfer'):
        rule='r024/bank/policy:59;r024/bank/policy:60' if name=='lower' else ''
        add('r024/bank/'+name,'mark.* family.*',rule)
    add('r024/closing/clock','duration')
    add('r024/closing/clock','meter','r024/closing/closing24:106')
    add('r024/join/join24','fitted.coef fitted.intercept','r024/join/join24:56')
    add('r024/join/join24','fitted.mean fitted.scale','r024/join/join24:56','normalization')
    add('r024/join/join24','temperature','r024/join/join24:58','calibration')
    for name in ('clock','last','recent','long'):
        add('r025/opening/touch25',name,'r025/opening/touch25:68='+name)
    add('r025/returns/returns25','score recent slope','r025/returns/returns25:74;r025/returns/returns25:75')
    add('r025/dances/dance25','examples.*.*.*.p','','lookup')
    return registry


def summarize(arrays):
    result=Counter()
    distinct=set()
    unique={}
    groups=defaultdict(list)
    for row,values in arrays:
        group=row['category']
        result[group]+=len(values)
        if group!='fit':
            continue
        distinct.update(values.tolist())
        result['nonzero']+=int(np.count_nonzero(values))
        key=(row['shape'],digest(values.tobytes()))
        unique[key]=len(values)
        groups[key].append(row['name'])
    result['distinct_numbers']=len(distinct)
    result['exact_array_dedup']=sum(unique.values())
    return dict(result),[g for g in groups.values() if len(g)>1]


def model_asset(n):
    return n.endswith('.npz') or (n.endswith('.json') and
       (n.startswith(('models/','r02')) and not n.endswith('/manifest.json')
        or n in ('results/pitch.json','rules09.json','gestures.json','timing.json',
                    'markings.json','positions.json','balance07.json','contours04.json')))


def flatten(v):
    if isinstance(v,dict):
        return [k for key in sorted(v) for k in flatten(v[key])]
    if isinstance(v,list):
        return [k for item in v for k in flatten(item)]
    if isinstance(v,np.ndarray):
        return v.ravel().tolist()
    assert type(v) in (int,float),str(v)[:80]
    return [v]


def read(raw,name):
    if name.endswith('.npz'):
        with np.load(BytesIO(raw),allow_pickle=False) as f:
            return dict(f)
    return json.loads(raw)


def capture(assets,registry,traces):
    details={}
    arrays=[]
    for name,b in sorted(assets.items()):
        item=read(b,name)
        checked=set()
        counts=Counter()
        for group,rule,category in registry.get(name,()):
            for path,value in select(item,group):
                assert path not in checked,path
                checked.add(path)
                try:
                    data=np.array(flatten(value),dtype='<f8')
                except Exception:
                    print('problem',name,path)
                    raise
                assert data.size and np.isfinite(data).all(),(name,path)
                if isinstance(value,dict):
                    shape='named-'+str(data.size)
                else:
                    try:
                        shape='x'.join(map(str,np.shape(value))) or '1'
                    except ValueError:
                        shape='ragged-'+str(data.size)
                record=dict(name=name+'#'+path,shape=shape,count=len(data),category=category,
                            executed=[n for n,t in traces.items() if seen(t,name,rule)],rule=rule)
                arrays.append((record,data))
                counts[category]+=data.size
        raw_count=numbers(item)
        assert sum(counts.values())<=raw_count,name
        details[name]=dict(bytes=len(b),numeric=raw_count,counts=counts,sha256=digest(b))
    return details,arrays


def main():
    assert __debug__
    STORE.mkdir(exist_ok=True,parents=True)
    traces={n:json.loads((STORE/(n+'.json')).read_bytes()) for n in PANELS}
    assert [t['calls'] for t in traces.values()]==[162,13,63]
    assert not traces['ordinary']['mismatch'] and not traces['modes']['mismatch']
    assert set(traces['audition']['mismatch'])=={'opening-up','pulse-dotted','pulse-even','pulse-three'}
    registry=schema()
    registry['r025/dances/dance25.json'] += [(k,'','lookup') for k in
        ('meters.*.*.base.p','meters.*.*.context.*.p','meters.*.*.title.*.p')]
    archive={}
    previous={}
    names={}
    final,archive_size=members('R025')
    model=json.loads(final['r025/manifest.json'])['sha256']
    assert all(t['model']==model for t in traces.values())
    assets={n:b for n,b in final.items() if model_asset(n)}
    assert not set(registry)-set(assets),set(registry)-set(assets)
    details,arrays=capture(assets,registry,traces)
    for version,(_,pin) in PACKS.items():
        parts,size=members(version)
        normalized=[(n.removeprefix('mr06/'),b) for n,b in parts.items()]
        portion={n:b for n,b in normalized if model_asset(n)}
        assert sum(model_asset(n) for n,b in normalized)==len(portion)
        assert not (set(previous)-set(portion)),set(previous)-set(portion)
        assert all(b==assets[n] for n,b in portion.items())
        subset=[(r,v) for r,v in arrays if r['name'].split('#')[0] in portion]
        summary,_=summarize(subset)
        archive[version]=dict(sha256=pin,zip=size,files=len(parts),unpacked=sum(map(len,parts.values())),
            model_assets=len(portion),asset_bytes=sum(map(len,portion.values())),
            numeric=sum(details[n]['numeric'] for n in portion),values=summary,
            added=sorted(set(portion)-set(previous)) if previous else [])
        names[version]=set(portion)
        previous=portion
    table('archives.json',archive)
    npz_parts=sorted(n for n in assets if n.endswith('.npz'))
    numeric_npz={n:details[n]['numeric'] for n in npz_parts}
    assert sum(numeric_npz.values())==sum(len(v) for r,v in arrays if '.npz#' in r['name'])
    panels={}
    by_file={}
    for category in ('stored','ordinary','modes','audition','union'):
        subset=[(r,v) for r,v in arrays if category=='stored' or
                (category=='union' and r['executed']) or category in r['executed']]
        summary,copies=summarize(subset)
        if category in traces:
            t=traces[category]
            requested=set(t['files']) & set(assets)
            summary['files_read']=len(requested)
            summary['coefficients_in_read_assets']=sum(len(v) for r,v in arrays if r['category']=='fit'
                and r['name'].split('#')[0] in requested)
            summary['calls']=t['calls']
            summary['performance_digest']=t['output']
            summary['kinds']=t['kinds']
        elif category=='union':
            loaded=set().union(*(t['files'] for t in traces.values()))
            summary['not_opened']=sorted(set(assets)-loaded)
            summary['files_read']=len(set(assets)&loaded)
            summary['coefficients_in_read_assets']=sum(len(v) for r,v in arrays if r['category']=='fit'
                and r['name'].split('#')[0] in loaded)
        summary['exact_duplicates']=copies
        summary['by_first_release']={version:sum(len(v) for r,v in subset if r['category']=='fit'
            and next(a for a,s in names.items() if r['name'].split('#')[0] in s)==version) for version in names}
        panels[category]=summary
        by_file[category]=Counter()
        for r,v in subset:
            if r['category']=='fit':
                by_file[category][r['name'].split('#')[0]]+=len(v)
    a=read(assets['models/full.npz'],'x.npz')
    b=read(assets['models/reinforced.npz'],'x.npz')
    assert a.keys()==b.keys() and all(np.array_equal(v*.5,b[k]) for k,v in a.items())
    panels['stored']['half_scaled_copy']=numbers(a)
    table('parameters.json',panels)
    with (HERE/'inventory.tsv').open('w') as out:
        print('asset','bytes','numeric',*by_file,sep='\t',file=out)
        for n,d in details.items():
            print(n,d['bytes'],d['numeric'],*(counts[n] for counts in by_file.values()),sep='\t',file=out)
    with (STORE/'blocks.tsv').open('w') as out:
        print('name','shape','category','count','executed','rule',sep='\t',file=out)
        for record,_ in arrays:
            print(*(record[k] for k in ('name','shape','category','count','executed','rule')),sep='\t',file=out)
    for k,v in archive.items():
        print(k,v['model_assets'],v['asset_bytes'],v['numeric'],v['values'])
    for k,v in panels.items():
        print(k,v['fit'],v['nonzero'],v['distinct_numbers'],v['exact_array_dedup'],v['by_first_release'])


if __name__=='__main__':
    main()

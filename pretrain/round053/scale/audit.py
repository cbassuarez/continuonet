"""R053 read-only census. Reuse R026's named fields, and decode newer weights explicitly."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import csv, json, os, struct, sys

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
LOCAL=ROOT/'local'
OUT=LOCAL/'round053/scale'
SITE=Path(os.environ.get('CONTINUONET_SITE', ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
NAME='player-1b2a8b9c5ff3'
SEAL='d55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf'
WEB='1db03ce80c5d94d5602e846010b8ab3be66b2eb5ebf87982d95d3fef430c4db1'
sys.path.insert(0,str(PRE/'round026/scale'))
import weights as w
import numpy as np

def readpack(path,pin):
    assert w.digest(path.read_bytes())==pin,path
    with ZipFile(path) as z:
        parts={name:z.read(name) for name in z.namelist()}
        assert len(parts)==len(z.infolist())
    return parts,path.stat().st_size,pin

def decode(pack,details,arrays):
    """Scale factors are calibration cells, not independent trained weights."""
    seen=set()
    def start(name,raw=None):
        seen.add(name)
        data=pack[name]
        item=json.loads(data) if raw is None else {}
        n=w.numbers(item) if raw is None else raw
        counts=Counter()
        details[name]=dict(bytes=len(data),numeric=n,counts=counts,sha256=w.digest(data))
        def add(key,x,category='fit'):
            a=np.asarray(x,dtype='<f8')
            assert a.size and np.isfinite(a).all()
            record=dict(name=name+'#'+key,shape='x'.join(map(str,a.shape)) or '1',
                        count=a.size,category=category)
            arrays.append((record,a.ravel()))
            counts[category]+=a.size
        return item,add

    data=pack['r027/state.bin']
    _,add=start('r027/state.bin',432+4)
    pos=0
    for key,n in [('W',80),('G',80),('U',256),('v',16)]:
        s,*values=struct.unpack_from('<d%db'%n,data,pos)
        add(key,values)
        add(key+'_scale',s,'calibration')
        pos+=n+8
    assert pos==len(data)

    pulse,add=start('r033/pulse33.json')
    for family in ('CP','SG'):
        m=pulse[family]
        for key in ('next','third'):
            for version in ('full','history'):
                add(f'{family}.{version}.{key}',m[version][key])
            table=m['i8'][key]['rows']
            for (a,s,row),orig in zip(table,m['full'][key],strict=True):
                assert orig[0]==a and np.max(np.abs(np.array(orig[1:])-np.array(row)*s))<=.500001*s
            add(f'{family}.i8.{key}',[[a]+row for a,s,row in table])
            add(f'{family}.i8.{key}_scale',[s for a,s,row in table],'calibration')

    rank,add=start('r038/learning/rank38.json')
    for key in ['bias','float','signed']:
        add(key,rank[key])
    s=rank['scale']
    assert np.max(np.abs(np.array(rank['float'])-s*np.array(rank['signed'])))<=.500001*s
    add('scale',s,'calibration')

    name='r045/hand45.json'
    hand,add=start(name)
    for key,shape in [('w',(75,32)),('v',(32,30))]:
        q=np.frombuffer(bytes.fromhex(hand[key]),np.int8).reshape(-1,len(hand[key+'s']))
        assert q.shape==shape
        details[name]['numeric']+=q.size
        add(key,q)
        add(key+'s',hand[key+'s'],'calibration')
    for key in ['b','c']:
        add(key,hand[key])

    roll,add=start('r049/gaps49.json')
    cells=np.array(roll['atoms'])
    assert cells.shape==(12,3) and abs(cells[:,0].sum()-1)<1e-10 and roll['n']==283
    add('mass',cells[:,0],'lookup')
    add('width_share',cells[:,1:],'prototype')
    for f in seen:
        assert sum(details[f]['counts'].values())==details[f]['numeric']-(2 if f.endswith('49.json') else 0),f
    return seen

def census():
    versions={n:(*w.members(n),w.PACKS[n][1]) for n in ['R008','R025']}
    versions['site']=readpack(SITE/'player.zip',WEB)
    versions['R052']=readpack(LOCAL/'round052'/(NAME+'.zip'),SEAL)
    parts=versions['R052'][0]
    manifest='r052/manifest.json'
    assert json.loads(parts[manifest])['files']=={n:w.digest(b) for n,b in parts.items() if n!=manifest}
    assets={n:b for n,b in parts.items() if w.model_asset(n)}
    registry=w.schema()
    for key in ['base.p','context.*.p','title.*.p']:
        registry['r025/dances/dance25.json'].append(('meters.*.*.'+key,'','lookup'))
    details,arrays=w.capture(assets,registry,{})
    added=decode(parts,details,arrays)
    assert set(n for n in set(parts)-set(versions['R025'][0]) if not n.endswith('.py'))==added|{manifest}
    baseline=json.loads((PRE/'round026/scale/archives.json').read_bytes())
    out={}
    maps={}
    for r,(files,size,pin) in versions.items():
        assert files['instrument/samples.json']==parts['instrument/samples.json']
        names=set(n for n in files if w.model_asset(n) or n in added)
        assert all(parts[n]==files[n] for n in names)
        maps[r]=names
        summary,dupes=w.summarize([(a,b) for a,b in arrays if a['name'].split('#')[0] in names])
        out[r]=dict(zip_sha256=pin,zip_bytes=size,files=len(files),assets=len(names),
                    asset_bytes=sum(len(files[n]) for n in names),
                    numeric=sum(details[n]['numeric'] for n in names),**summary)
        if r in baseline:
            assert all(summary[k]==v for k,v in baseline[r]['values'].items()),r
        if r=='site':
            assert not set(n for n in set(files)-set(parts) if not n.endswith('.py'))
            assert all((ROOT/'player'/n).read_bytes()==b for n,b in files.items())
    assert set(details)==maps['R052']
    assert out['R052']['fit']==35259
    full,half=[w.read(assets['models/'+k+'.npz'],'x.npz') for k in ['full','reinforced']]
    assert full.keys()==half.keys() and all(np.array_equal(v*.5,half[k]) for k,v in full.items())
    omit=[a['name'] for a,b in arrays if a['category']=='fit' and ('.i8.' in a['name']
         or a['name']=='r038/learning/rank38.json#signed')]
    filtered,_=w.summarize([(a,b) for a,b in arrays if a['name'] not in omit and
                            not a['name'].startswith('models/reinforced.npz#')])
    out['R052']['extra_float_views_as_byte']=sum(a['count'] for a,b in arrays if a['name'] in omit)
    out['R052']['half_scaled_copy']=w.numbers(half)
    out['R052']['collapse_dual_half_exact']=filtered['exact_array_dedup']
    assert filtered['exact_array_dedup']==33643
    assert (maps['R008'] | maps['site'])<=maps['R025']<=maps['R052']
    out['R052']['ratio_vs_R008']=round(out['R052']['fit']/out['R008']['fit'],5)
    with (HERE/'inventory.tsv').open('w') as f:
        write=csv.writer(f,delimiter='\t',lineterminator='\n').writerow
        fields=('fit','normalization','calibration','prototype','lookup')
        write(['asset',*maps,'bytes','numeric',*fields,'sha256'])
        for name,d in sorted(details.items()):
            write([name,*[int(name in m) for m in maps.values()],d['bytes'],d['numeric'],
                   *[d['counts'][key] for key in fields],d['sha256']])
    return out,json.loads(parts['instrument/samples.json']),parts

def write(path,x):
    path.write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n')

def blob(path):
    return w.digest(path.read_bytes())

def instruments(samples):
    base=json.loads((PRE/'round024/samples/results.json').read_bytes())
    prior=base['inventory']
    assert samples['commit']==prior['commit']
    keys={Path(x['file']).stem:x for x in samples['items']}
    assert all(x['source'].endswith('_rr1.wav') for x in keys.values())
    assert len(keys)==len({x['sha'] for x in keys.values()})==100
    bank=SITE/'samples'
    files={f.stem:blob(f) for f in bank.glob('*.mp3')}
    assert set(files)==set(keys) and len(set(files.values()))==100
    flacs=LOCAL/'pretrain/round-009/audio-player/instrument/cache'
    lossless={f.stem:blob(f) for f in flacs.glob('*.flac')}
    assert set(lossless)==set(keys)
    assert blob(ROOT/'player/instrument/samples.json')==base['sha256']['samples.json']
    assert json.loads((ROOT/'player/instrument/samples.json').read_bytes())==samples
    sources={p.name:blob(p) for p in (SITE/'audio.js',SITE/'instrument.json',bank/'room.flac')}
    for k,v in sources.items():
        assert v==base['sha256'][k],k
    for label,inventory in [('mp3',files),('flac',lossless)]:
        k=label+'_fingerprint'
        sources[k]=w.digest(json.dumps(inventory,sort_keys=True).encode())
        assert prior[k]==sources[k]
    table=json.loads((SITE/'instrument.json').read_bytes())
    m={int(k):v for k,v in table['keys'].items()}
    assert set(m)==set(range(35,86))
    assert set(table['pipes'])==set(k for k in keys if k.startswith('organ'))
    layers=('harpsichord','release','organ8','organ4')
    root={}
    for layer in layers:
        expected=[i+(layer=='release' and i==58) for i in range(36,85,2)]
        assert sorted(v['m'] for v in keys.values() if v['label']==layer)==expected
        for i,item in m.items():
            f,rate,db=item[layer]
            assert keys[f]['label']==layer and 0<rate<2 and np.isfinite(db)
            assert 1.9<item['octave']<2.1
            root[layer,i]=keys[f]['m']
            assert abs(i-root[layer,i])==min(abs(i-j) for j in expected)<=1
    panel=LOCAL/'round052/transfer'/(NAME+'.json')
    assert blob(panel)=='3b8a395c4d5381b4114eab0b434963d2e76491aacce05bd5a738017a248b094b'
    cases=json.loads(panel.read_bytes())
    assert cases['archive']==SEAL
    def canonical(x):
        return w.digest(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
    inst={canonical(n):n for n in ('organ','harpsichord')}
    reg={canonical(dict(rank=r,from_event=0)):r for r in ('8','8+4')}
    readings=Counter()
    calls={key:Counter() for key in layers}
    hands=Counter()
    total=extra=0
    for record in cases['records']:
        row=record['plain']
        assert row['status']=='ordinary' and row['judge']=='accepted'
        name=inst[row['meta']['instrument']]
        rank=reg[row['meta']['registration']]
        readings[name+' '+rank]+=1
        notes=row['rows']
        assert sorted((i,t,e,h) for _,i,t,e,h,_ in row['actual'])==sorted(
            (n['pitch'],n['tick'],n['end'],n['hand']) for n in notes)
        for n in notes:
            total+=1
            i=n['pitch']
            assert i in m and (n['track']==2)==(n['hand']=='R')
            hands[n['hand']]+=1
            upper=rank=='8+4' and n['track']==2
            if name=='organ':
                calls['organ8'][i]+=1
                if upper:
                    calls['organ4'][i]+=1
            else:
                calls['harpsichord'][i]+=1
                calls['release'][i]+=1
                extra+=int(upper)
    demand={}
    for layer,d in calls.items():
        count=sum(d.values())
        near=Counter({i:v for i,v in d.items() if root[layer,i]!=i})
        demand[layer]=dict(calls=count,exact_root=count-sum(near.values()),neighbor=sum(near.values()),
                           pitches=len(d),range=[min(d),max(d)] if d else [],
                           roots_used=len({root[layer,i] for i in d}),top_neighbor=near.most_common(5))
    write(OUT/'pitch.json',dict(calls=calls,mp3=files,flac=lossless))
    assert total==sum(sum(calls[k].values()) for k in ('organ8','harpsichord'))==8641
    return dict(license=prior['license'],source_commit=samples['commit'],map_commit=table['commit'],
                roots_per_layer=25,exact_range_step2=[36,84],release_root_replacement=[58,59],mapped=[min(m),max(m)],layers=layers,
                sha256=sources,assets={k:prior[k] for k in ('identities','mp3_bytes','flac_bytes',
                'generated_room_bytes','independent_takes_per_slot','recorded_velocity_layers_per_slot')},
                R052_transfer=dict(panel=blob(panel),ordinary=readings,contacts=total,hands=hands,
                derived_harp_octave=extra,demand=demand))

def evidence(parts):
    """Join the earlier aggregate reports. Never sum rows from unlike tasks or splits."""
    pins={}
    def read(name):
        path=PRE/('round'+name+'.json')
        pins[str(path.relative_to(ROOT))]=blob(path)
        return json.loads(path.read_bytes())
    history=read('026/scale/coverage')
    v=history['vocabulary']
    # Count independent descriptor identities using the same transposition and tempo conventions.
    from fractions import Fraction
    paths=set()
    rhythms=set()
    for key,field in [('division12',None),('scale13','paths'),('flourish11','shapes')]:
        item=json.loads(parts['models/'+key+'.json'])
        rows=item[field] if field else item
        assert len(rows)==v[key]['stored']
        assert sum(bool(row.get('reflected')) for row in rows)==v[key]['reflected']
        for row in rows:
            if row.get('reflected'):continue
            steps=tuple(row['steps'])
            t=row.get('ticks',row.get('written_ticks'))
            paths.add(steps)
            rhythms.add((steps,tuple(Fraction(i,sum(t)) for i in t)))
    assert len(paths)==v['union_no_reflections']['signed_patterns']
    assert len(rhythms)==v['union_no_reflections']['with_relative_timing']
    touches=json.loads(parts['models/touches.json'])
    refs={tuple(map(int,row['ref'])) for row in touches}
    assert len(touches)==len(refs)==v['touches']['rows']
    assert len({(a,b) for a,_,_,b in refs})==v['touches']['sites']
    assert len(json.loads(parts['rules09.json'])['corpus'])==v['rules09']['rows']
    donors={key:v[key] for key in ('touches','touch','gestures04','rules09','division12',
              'scale13','flourish11','union_no_reflections')}
    written=history['written']
    s=written['S01_R022_R024']['train']
    old=read('026/banks/inventory')['total']['train']
    data=read('028/growth/inventory')
    ledger=read('028/growth/ledger')
    assert data['sha256']==pins['pretrain/round028/growth/ledger.json']
    def screen(prior):
        train=[r for r in ledger if r['split']=='train' and (r['source']=='prior')==prior and 'reject' not in r]
        counts=dict(files=len(train),groups=len({r['group'] for r in train}))
        for key in ('grips','marked','signs','marks'):
            counts[key]=sum(r[key] for r in train)
            assert counts[key]==data['totals']['R026/train' if prior else 'new/train'][key]
            counts[key+'_groups']=len({r['group'] for r in train if r[key]})
        return counts
    earlier=screen(True)
    extra=screen(False)
    net=read('027/precision/results')['observations']['train']
    fit=read('033/inventory')['totals']['fit']
    routes=read('038/learning/results')['coverage']['train']
    hand=read('045/learn/split')['groups']
    metrics=read('045/learn/metrics')['int8']
    split={}
    for role in ('fit','dev','held'):
        group=[r for r in hand if r['split']==role]
        split[role]=dict(designs=len(group),windows=sum(r['n'] for r in group))
        assert split[role]['windows']==metrics[role]['n']
    rolls=read('048/roll/results')['strict']
    width=read('045/scale/summary')
    family=read('031/evidence/counts')['counts']['keyboard_train']
    signs=read('047/bass/counts')['written']
    kbd=dict(R008_period=written['period_R008'],
             R022_R024=dict(files=s['files'],groups=s['groups'],overlap_R008=s['earlier_R008_train_paths'],
                  rows=s['counts']['other']+s['counts']['rows'],paired=s['R024_pairs']),
             R026_upper=dict(files=old['kept'],groups=old['groups'],hosts=sum(old['sign'].values()),
                  marked=sum(old['sign'].values())-old['sign']['plain']),
             R026_XML_only=earlier,R028_addition=extra,R033_dance=fit,
             R031_cadence=dict(geometry=family['geometry'],marked={role:{k:family[role]['all'][k]['marked']
                  for k in ('half','home')} for role in ('early','approach','arrival')}),
             R047_lower={k:{n:row[n] for n in ('hosts','single_mordent')} for k,row in signs.items()
                         if k in ('original','upper_space')})
    train=history['performance']['splits']['train']
    return dict(archive_references=donors,written_training=kbd,
        ACoRD=dict(works=5,players=history['performance']['players'],takes=history['performance']['takes'],
                   train_takes=train['takes'],R023=train['practice_R023'],R027=net,
                   R048_rises=dict(rows=rolls['n_fit'],players=rolls['players'])),
        synthetic=dict(R038={k:routes[k] for k in ('requests','proposals','positive','sites')},R045=split),
        width_trials=dict(R022=[r for k,r in written['scaling_R022'].items() if k.startswith('247/')],
                 R045=[{k:r[k] for k in ('params','width','dev','loss')} for r in width['rows'] if r['designs']==21]),
        prior_reports=pins)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    packs,samples,parts=census()
    audio=instruments(samples)
    corpus=evidence(parts)
    write(HERE/'results.json',dict(packs=packs,corpus=corpus,instruments=audio,
          inventory_sha256=blob(HERE/'inventory.tsv'),weights_schema=blob(PRE/'round026/scale/weights.py')))
    print(blob(HERE/'results.json'), 'results.json')

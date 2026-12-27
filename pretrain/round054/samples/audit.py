"""Verify metadata and actual single-note inventory, without fetching or relabelling keys."""
from collections import Counter
from hashlib import sha256,sha1
from pathlib import Path
import json, math, os, re, subprocess, sys

for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
WORK=LOCAL/'round054/samples'
TIMBRE=LOCAL/'work/timbre'
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
sys.path.insert(0,str(ROOT/'player/instrument'))
import render
LAYER=('harpsichord','release','organ8','organ4')
PITCHES=(67,69)
SEAL='c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_bytes())

def write(p,obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')

def git_blob(p):
    data=p.read_bytes()
    return sha1(b'blob %d\0'%len(data)+data).hexdigest()

def stream_md5(p):
    with p.open('rb') as fp:
        h=fp.read(42)
    assert h[:4]==b'fLaC' and h[4]&127==0 and h[5:8]==b'\0\0\x22'
    assert int.from_bytes(h[26:42],'big')>0
    return h[26:42].hex()

def midi(name):
    # Infer the convention independently against all 100 manifest members below.
    letter,sharp,octave=re.search(r'_([A-G])(#?)(\d+)_rr\d+\.wav$',name).groups()
    return 12*(int(octave)+2)+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[letter]+int(bool(sharp))

def inventory():
    manifest=ROOT/'player/instrument/samples.json'
    audit=read(ROOT/'pretrain/round024/samples/results.json')
    for k,p in [('samples.json',manifest),('list.json',TIMBRE/'list.json'),
                ('instrument.json',SITE/'instrument.json'),('audio.js',SITE/'audio.js')]:
        assert digest(p)==audit['sha256'][k]
    refs=read(manifest)
    catalog=read(TIMBRE/'list.json')
    assert not catalog['truncated'] and catalog['sha']==refs['commit']==SEAL
    assert catalog['url']=='https://api.github.com/repos/sgossner/VCSL/git/trees/'+SEAL
    assert SEAL in (TIMBRE/'README.md').read_text() and 'CC0 1.0' in (TIMBRE/'README.md').read_text()
    assert 'Versilian Community Sample Library' in (ROOT/'player/SOURCES.md').read_text()
    entries={r['path']:r for r in catalog['tree'] if r['type']=='blob'}
    ids=set()
    roots={}
    fingerprints={}
    for row in refs['items']:
        path=row['source']
        assert row['m']==midi(path) and row['source'].endswith('_rr1.wav')
        assert row['sha']==entries[path]['sha']==git_blob(TIMBRE/'cache'/row['file'])
        ids.add(row['sha'])
        parent=str(Path(path).parent)
        assert roots.setdefault(parent,row['label'])==row['label']
        key=Path(row['file']).stem
        fingerprints[key]=stream_md5(TIMBRE/'cache'/(key+'.flac'))
    assert len(ids)==len(set(fingerprints.values()))==100 and set(roots.values())==set(LAYER)
    folders=[TIMBRE/'cache',LOCAL/'work/check-sound/Timbre/cache']
    for directory in (LOCAL/'work',LOCAL/'pretrain'):
        folders.extend(directory.rglob('instrument/cache'))
    folders.extend(LOCAL.glob('round*/player-*/instrument/cache'))
    count=Counter()
    for folder in set(folders):
        for f in folder.glob('*.flac'):
            md5=stream_md5(f)
            assert md5 in fingerprints.values(),f
            count[md5]+=1
    assert len(count)==100
    rows={key:[] for key in LAYER}
    more=[]
    other=Counter()
    for path,r in entries.items():
        if not path.lower().endswith('.wav'):continue
        folder=str(Path(path).parent)
        if folder in roots:
            key=roots[folder]
            rows[key].append(midi(path))
            if r['sha'] not in ids:
                more.append(dict(layer=key,key=midi(path),bytes=r['size'],sha=r['sha'],file=path))
        elif ('Harpsichord,' in path or 'Renaissance Organ/' in path) and re.search(r'_[GA]3_rr\d+\.wav$',path):
            other[folder]+=1
    info={}
    for key,notes in rows.items():
        installed={r['m'] for r in refs['items'] if r['label']==key}
        assert sorted(set(notes)-installed)==sorted(n['key'] for n in more if n['layer']==key)
        assert not set(PITCHES).intersection(notes)
        info[key]=dict(catalog=len(notes),installed=len(installed),
                       additional_midi=sorted(set(notes)-installed),targets=sorted(set(PITCHES).intersection(notes)))
    assert all(r['key']<35 or r['key']>85 for r in more)
    write(WORK/'extra_catalog.json',more)
    return dict(commit=SEAL,license_blob=entries['LICENSE']['sha'],catalog_sha256=digest(TIMBRE/'list.json'),
         entries=len(catalog['tree']),verified_blobs=len(ids),cache_entries=sum(count.values()),
         stream_ids=len(count),layers=info,uninstalled_files=len(more),
         other_folders_with_matching_pitch=other,matching_available=0,
         outside_keyboard_bytes=sum(r['bytes'] for r in more))

def decode(path):
    data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1',
                                   '-i',str(path),'-ar','44100','-ac','2','-f','f32le','-'])
    return np.frombuffer(data,dtype='<f4').reshape(-1,2)

def exercise():
    # Use the existing R053 verified demand counts. Require matching encoded samples.
    earlier=ROOT/'pretrain/round053/scale/results.json'
    previous=read(earlier)['instruments']
    panel=previous['R052_transfer']
    fingerprints={p.stem:digest(p) for p in (SITE/'samples').glob('*.mp3')}
    assert sha256(json.dumps(fingerprints,sort_keys=True).encode()).hexdigest()==previous['sha256']['mp3_fingerprint']
    mapping=read(SITE/'instrument.json')['keys']
    rows=[]
    for key in LAYER:
        demand=dict(panel['demand'][key]['top_neighbor'])
        for n in PITCHES:
            name,rate,gain=mapping[str(n)][key]
            src=int(name.split('-')[-1])
            assert src==n-1
            raw=decode(TIMBRE/'cache'/(name+'.wav'))
            bank=decode(SITE/'samples'/(name+'.mp3'))
            assert len(bank)/rate>=1.25 or key=='release'
            # Dry sample, no additional registered octave. This is a linear interpolation
            # approximation of playback, not a capture of a browser audio context.
            t=np.arange(min(math.floor((len(bank)-1)/rate),render.frames(1.3)))*rate
            i=t.astype('int64')
            played=bank[i]+(bank[i+1]-bank[i])*(t-i)[:,None]
            played*=10**(gain/20)*(.36 if key=='release' else 1)
            a,b={'release':(0,.12),'harpsichord':(0,.3)}.get(key,(.3,1.2))
            window=played[render.frames(a):render.frames(b)]
            rms=round(float(render.db(window)),3)
            item=dict(layer=key,midi=n,source=name,rate=rate,gain_db=gain,dry_rms_db=rms,
                      demand=demand[n],mapped_seconds=round(len(bank)/(44100*rate),4))
            if key!='release':
                multiplier=2 if key=='organ4' else 1
                f=440*2**((src-69)/12)*multiplier
                target=render.target(n)*multiplier
                error=render.cents(raw,f)
                item.update(target_hz=round(target,5),dry_cents=round(render.cents(played,target),4),
                            source_cents_from_440=round(error,4),source_cents_from_target=round(error+1200*math.log2(f/target),3))
                assert abs(item['source_cents_from_440'])<25
            rows.append(item)
    total=sum(r['demand'] for r in rows if r['layer'] in ('harpsichord','organ8'))
    assert total==1229 and panel['contacts']==8641
    return dict(target_contacts=total,primary_calls=panel['contacts'],comparison=rows,
        max_abs_dry_cents=max(abs(r['dry_cents']) for r in rows if 'dry_cents' in r),
        renderer_sha256=digest(ROOT/'player/instrument/render.py'),map_sha256=digest(SITE/'instrument.json'),
        counts_sha256=digest(earlier))

if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    results=dict(inventory=inventory(),existing=exercise())
    write(HERE/'results.json',results)
    print(digest(HERE/'results.json'),'results.json')

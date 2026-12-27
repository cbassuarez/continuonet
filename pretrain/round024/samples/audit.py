"""Read-only VCSL inventory, installed mappings, dry rank analysis and observed demand."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
import json, math, os
from pathlib import Path
from subprocess import check_output
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAB = Path(os.getenv('CONTINUONET_SITE', ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
OUT = ROOT/'local/round024/samples'
TIMBRE = ROOT/'local/work/timbre'
MANIFEST = ROOT/'player/instrument/samples.json'
BANK = ROOT/'local/pretrain/round-009/audio-player/instrument/cache'
RANKS = ('harpsichord','release','organ8','organ4')
SR = 44100


def read(path):
    return json.loads(path.read_bytes())


def hashfile(path):
    return sha256(path.read_bytes()).hexdigest()


def git_id(p):
    data = p.read_bytes()
    return sha1(b'blob %d\0'%len(data)+data).hexdigest()


def stream(p):
    with p.open('rb') as f:
        header=f.read(42)
    assert header[:4]==b'fLaC' and header[4]&127==0 and header[5:8]==b'\0\0\x22'
    bits = int.from_bytes(header[18:26],'big')
    md5 = header[26:42].hex()
    assert int(md5,16)>0
    return md5,(bits & ((1<<36)-1))/(bits>>44)


def pcm(p):
    return check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1',
                         '-i',str(p),'-ar',str(SR),'-ac','2','-f','f32le','-'])


def inventory():
    spec = read(MANIFEST)
    src = read(TIMBRE/'samples.json')
    assert spec==read(BANK.parent/'samples.json') and spec['commit']==src['commit']
    assert sorted(src['items'],key=lambda r:r['file'])==sorted(spec['items'],key=lambda r:r['file'])
    index = read(TIMBRE/'list.json')
    assert index['sha']==spec['commit'] and not index['truncated']
    entries = {r['path']:r for r in index['tree'] if r['type']=='blob'}
    files = {Path(r['file']).stem:r for r in spec['items']}
    assets = LAB/'samples'
    assert set(files)=={p.stem for p in assets.glob('*.mp3')}=={p.stem for p in BANK.glob('*.flac')}
    digests,lossless,streams,durations = {},{},{},{}
    raw_bytes = 0
    for name,r in sorted(files.items()):
        orig = TIMBRE/'cache'/r['file']
        src = BANK/(name+'.flac')
        assert git_id(orig)==r['sha']==entries[r['source']]['sha']
        assert r['source'].endswith('_rr1.wav')
        raw_bytes+=orig.stat().st_size
        assert pcm(orig)==pcm(src)
        streams[name],durations[name]=stream(src)
        digests[name]=hashfile(assets/(name+'.mp3'))
        lossless[name]=hashfile(src)
    known = {r['sha'] for r in files.values()}
    assert len(files)==len(known)==len(set(digests.values()))==len(set(streams.values()))==100
    old = {git_id(p) for p in (ROOT/'local/work/bank').glob('*.wav')}
    assert old<=known
    dirs = [TIMBRE/'cache',ROOT/'local/work/check-sound/Timbre/cache']
    for base in ('work','pretrain'):
        dirs.extend((ROOT/'local'/base).rglob('instrument/cache'))
    extras,seen = [],Counter()
    for path in sorted(set(dirs)):
        for file in path.glob('*.flac'):
            sig,seconds = stream(file)
            if sig!=streams.get(file.stem):
                extras.append(str(file.relative_to(ROOT)))
            seen[sig]+=1
    assert not extras,extras
    # Catalog records alone do not count as locally available recordings.
    target_dirs = {str(Path(r['source']).parent) for r in files.values()}
    absent = [Path(k).name for k,r in entries.items() if str(Path(k).parent) in target_dirs
              and k.endswith('.wav') and r['sha'] not in known]
    info = dict(license='VCSL CC0, player/SOURCES.md',commit=spec['commit'],identities=len(known),
         raw_bytes=raw_bytes,flac_bytes=sum(p.stat().st_size for p in BANK.glob('*.flac')),
         mp3_bytes=sum(p.stat().st_size for p in assets.glob('*.mp3')),
         generated_room_bytes=(assets/'room.flac').stat().st_size,
         git_blob_verified=len(known),decoded_pcm_matches=len(files),prior_wavs_shared=len(old),
         cache_paths=len(set(dirs)),flac_entries=sum(seen.values()),stream_ids=len(seen),
         same_folder_catalog_only=sorted(absent),independent_takes_per_slot=1,
         midi_velocity=80,recorded_velocity_layers_per_slot=1,roots={rank:sorted(r['m'] for r in files.values()
                   if r['label']==rank) for rank in RANKS},
         mp3_fingerprint=sha256(json.dumps(digests,sort_keys=True).encode()).hexdigest(),
         flac_fingerprint=sha256(json.dumps(lossless,sort_keys=True).encode()).hexdigest())
    return info,files,durations


def target(m):
    # Same A415 quarter-comma lattice as the native instrument.
    i = (-3,4,-1,-6,1,-4,3,-2,5,0,-5,2)[m%12]
    return 415*5**(i/4)*2**((m-69-7*i)//12)


def power(m,keys):
    def rank(label):
        name,rate,gain = keys[m][label]
        x = np.frombuffer(pcm(LAB/'samples'/(name+'.mp3')),dtype='<f4').reshape(-1,2)
        idx = np.arange(round(SR*.30),round(SR*1.1))*rate
        assert idx.max()<len(x)
        return np.stack([np.interp(idx,np.arange(len(x)),ch) for ch in x.T],axis=1)*10**(gain/20)
    a,b=rank('organ8'),rank('organ4')
    n=len(a)
    window=np.hanning(n)
    def db(x):
        return round(float(10*np.log10(np.mean(np.abs(x)**2)+1e-16)),3)
    f=target(m)
    out={}
    for name,hz in [('fundamental',f),('keyed_fifth',target(m+7)),('octave',2*f),
                    ('twelfth',3*f),('two_octaves',4*f),('third_partial_of_four',6*f)]:
        kernel = window*np.exp(-2j*np.pi*hz*np.arange(n)/SR)*2/window.sum()
        solo,added,together=(db(kernel@x) for x in (a,b,a+b))
        out[name]=dict(hz=round(hz,4),eight=solo,four=added,both=together,
                       change_to_eight_db=round(solo-together,3))
    return dict(key=m,eight=keys[m]['organ8'],four=keys[m]['organ4'],window_ms=[300,1100],
                dry_stereo_rms_dbfs={'eight':db(a),'four':db(b),'both':db(a+b)},partial_db=out)


def run():
    info,files,durations = inventory()
    schedule = read(OUT/'schedule.json')
    lengths = schedule['lengths']
    demand = read(OUT/'demand.json')
    mapping = read(LAB/'instrument.json')
    keys = {int(k):v for k,v in mapping['keys'].items()}
    assert sorted(keys)==list(range(35,86))
    assert len(lengths)==101 and schedule['sr']==SR
    for m,opts in keys.items():
        for rank in RANKS:
            name,rate,gain = opts[rank]
            root=files[name]
            assert root['label']==rank and abs(root['m']-m)<=1 and rate>0 and math.isfinite(gain)
            assert root['m']==min(info['roots'][rank],key=lambda n:(abs(n-m),n))
            if rank.startswith('organ'):
                pipe = mapping['pipes'][name]
                assert 0<pipe['loop'][0]<pipe['loop'][1]<pipe['edge']<lengths[name+'.mp3']
                assert abs(rate-target(m)/target(root['m']))<=.00000051
    layers = defaultdict(list)
    cold = defaultdict(list)
    relocations = []
    neighbor = Counter(recoverable_from_uncut_root=0)
    repeats = Counter()
    for r,s in zip(demand,schedule['cases'],strict=True):
        assert r['id']==s['id']
        ins=r['id'][-1]
        organ=ins=='organ'
        reading = r['reference']
        size=s['reference']
        d = dict(all_bytes=size['standard'][1],needed_bytes=size['exact'][1],
                 spare_roots=size['standard'][0]-size['exact'][0])
        cold[ins].append(d)
        if any(n[3] for n in reading['notes']):
            cold['mixed'].append(d)
        previous = {}
        for m,t,u,extra in reading['notes']:
            if m in previous and t-previous[m] <= .5:
                repeats[ins]+=1
            previous[m]=t
            for rank in (['organ8']+['organ4']*extra if organ else ['harpsichord','release']):
                name,rate,_ = keys[m][rank]
                root=files[name]['m']
                layers[rank].append((m,name,m-root))
                if rank!='harpsichord':
                    continue
                if (u-t)*rate>lengths[name+'.mp3']:
                    neighbor['beyond_installed_decay']+=1
                    if (u-t)*rate<=durations[name]:
                        neighbor['recoverable_from_uncut_root']+=1
                # Counterfactual only. The other root is a different key, never an extra take.
                opposite = 2*m-root
                if abs(root-m)==1 and opposite in info['roots'][rank]:
                    neighbor['two_equidistant_roots']+=1
                    if previous.get(('other',m)) is not None and t-previous['other',m]<=.5:
                        neighbor['rapid_repeat_with_other_root']+=1
                    previous['other',m]=t
                    alt,alt_rate,_ = keys[opposite][rank]
                    projected=alt_rate*target(m)/target(opposite)
                    if ((u-t)*rate>lengths[name+'.mp3'] and
                        (u-t)*projected<=lengths[alt+'.mp3']):
                        neighbor['longer_adjacent_root_would_fit']+=1
        if 'move' in r:
            move = r['move']
            m,t,u,old = move['prior']
            _,t2,u2,new = move['after']
            assert u==u2 and not new
            if old:
                assert u-t>=1.1 and u-t2>=1.1
            relocations.append(dict(source=r['id'],pitch=m,bass=move['bass'],event=move['event'],
                           lost_four=bool(old),shift_ms=round((t2-t)*1000,3)))
    rank_info={}
    for rank,rows in layers.items():
        pitches,roots,delta = zip(*rows)
        rank_info[rank]=dict(contacts=len(rows),pitches=len(set(pitches)),range=[min(pitches),max(pitches)],
              distinct_recordings=len(set(roots)),root_delta=Counter(delta),top_missing=Counter(
                  m for m,_,d in rows if d).most_common(6))
        if rank.startswith('organ'):
            calls=[v for x in schedule['cases'] for v in x['reference']['releases'] if v['rank']==rank]
            assert len(calls)==len(rows)
            fall=[c for c in calls if not c['recorded']]
            rank_info[rank].update(recorded_tails=len(calls)-len(fall),short=sum(c['ms']<500 for c in calls),
                      fallback=len(fall),looped_before_join=sum(c['loop'] for c in calls),
                      fallback_by_pitch=Counter(c['m'] for c in fall).most_common(6))
    savings={}
    for name,xs in cold.items():
        a,b = (sum(r[k] for r in xs) for k in ('all_bytes','needed_bytes'))
        savings[name]=dict(readings=len(xs),standard=a,exact=b,saved_bytes=a-b,saved_pct=round((a-b)*100/a,2),
           removed_requests=sum(r['spare_roots'] for r in xs),improved=sum(r['spare_roots']>0 for r in xs))
    origins = {p.name:hashfile(p) for p in (MANIFEST, TIMBRE/'list.json', LAB/'instrument.json', LAB/'audio.js',
              LAB/'samples/room.flac',OUT/'demand.json',OUT/'schedule.json',HERE/'load24.mjs')}
    moved = sorted(set(r['pitch'] for r in relocations if r['lost_four']))
    assert len(demand)==len(schedule['cases'])==96 and len(relocations)==13
    assert sum(r['lost_four'] for r in relocations)==2 and moved==[65]
    assert all(s['saved_bytes']>=0 for s in savings.values()) and savings['mixed']['saved_bytes']>0
    assert all(rank_info[k]['contacts']==rank_info[k]['recorded_tails']+rank_info[k]['fallback']
               for k in ('organ8','organ4'))
    report = dict(inventory=info,sha256=origins,replayed=len(demand),mapping_keys=len(keys),
             contacts=sum(len(r['reference']['notes']) for r in demand),layers=rank_info,
             within_500ms=repeats,neighbor_diagnostics=neighbor,loads=savings,
             redistributions=relocations,diagnostic_spectra=[power(m,keys) for m in moved])
    (HERE/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print('Verified',info['identities'],'originals,',info['flac_entries'],'cached,',len(demand),'references')


if __name__=='__main__':
    run()

"""Count source identities rather than storage copies, resampling or repeated windows."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import os
import zipfile
from gesture22 import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SITE = Path(os.getenv('CONTINUONET_SITE', ROOT.parent/'cbassuarez.github.io')) / 'public/labs/continuonet'
WORK = ROOT / 'local/work'
TRIAL = ROOT / 'local/pretrain/round-021/trial'
OUT = ROOT / 'local/round022/gesture'
HASHES = {}


def source(path):
    data = path.read_bytes()
    label = 'lab/'+str(path.relative_to(SITE)) if path.is_relative_to(SITE) else str(path.relative_to(ROOT))
    HASHES[label] = digest(data)
    return data


def read(path):
    return json.loads(source(path))


def instruments():
    manifest=read(ROOT/'player/instrument/samples.json')
    declared={r['file'].split('.')[0]:r for r in manifest['items']}
    hashes={r['sha'] for r in declared.values()}
    cache=ROOT/'local/pretrain/round-009/audio-player/instrument/cache'
    assert manifest == read(cache.parent / 'samples.json')
    flac={p.stem:p for p in cache.glob('*.flac')}
    mp3={p.stem:p for p in (SITE / 'samples').glob('*.mp3')}
    assert set(flac)==set(mp3)==set(declared)
    variants={}
    for name,paths in [('cache',flac),('lab',mp3)]:
        actual={k:digest(path.read_bytes()) for k,path in sorted(paths.items())}
        variants[name]=dict(bytes=sum(f.stat().st_size for f in paths.values()), unique=len(set(actual.values())),
                            manifest=digest(json.dumps(actual,sort_keys=True).encode()))
    keys=read(SITE/'instrument.json')['keys']
    classes={}
    for label in sorted(set(r['label'] for r in declared.values())):
        defs={k:v for k,v in declared.items() if v['label']==label}
        shifts=Counter(int(n)-defs[entry[label][0]]['m'] for n,entry in keys.items())
        classes[label]=dict(roots=len(defs), pitch_shifts=shifts)
    old=WORK/'bank'
    upstream=read(old/'english.json')
    index={r['name']:r['sha'] for r in upstream}
    present=set()
    for p in old.glob('*.wav'):
        data=p.read_bytes()
        sha=hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()
        assert index['ZuckermannKitHarpsi_Normal_Sus_'+p.stem+'_rr1.wav']==sha
        present.add(sha)
    return dict(vcsl_commit=manifest['commit'],classes=classes, unique_sources=len(hashes),
                physical_keys=len(keys), versions=variants, old_english_manifest=len(set(index.values())),
                old_english_wav=len(present), old_english_shared=len(present&hashes),
                old_english_additional_local=len(present-hashes),
                catalogue_only_outside_lab=len(set(index.values())-hashes-present),
                license='VCSL CC0, see player/SOURCES.md')


def openings():
    path=ROOT/'player/models/touch.json'
    played=read(path)
    outer=read(ROOT/'player/models/touches.json')
    assert played == read(TRIAL/'models/touch.json')
    with zipfile.ZipFile(SITE/'player.zip') as z:
        assert z.read('models/touch.json')==path.read_bytes()
        assert z.read('models/touches.json')==(ROOT/'player/models/touches.json').read_bytes()
    # Original source key is the index into each raw ACoRD take, per player/touch.py.
    triplets={(tuple(played['sources'][sid]),idx,tuple(order),tuple(offsets))
              for order,offsets,_,idx,sid in played['rolls'] if len(order)==3}
    positions={tuple(r['ref']) for r in outer}
    records=[json.loads(line) for line in source(OUT/'rows.jsonl').splitlines()]
    train=[r for r in records if r['work']<=3]
    input_ids={(r['work'],r['player'],r['take']) for r in train}
    assert input_ids==set(map(tuple,played['sources']))
    # Resolve exact first-contact and subsequent time/rank matches, without attaching window-count credit.
    import sys
    sys.path.insert(0,str(ROOT/'player'))
    import align
    raw=align.readzip(WORK/'acord.zip')[1]
    overlap=Counter()
    for r in train:
        tag=(r['work'],r['player'],r['take'])
        rows=[raw[tag][i] for i in r['ids']]
        keys=sorted(r['keys'])
        rank=tuple(keys.index(m) for m,t,d in rows)
        offsets=tuple(round(t-rows[0][1],6) for m,t,d in rows)
        if (tag,r['ids'][0],rank,offsets) in triplets:
            overlap[r['kind']]+=1
    g=read(TRIAL/'mr06/gestures.json')
    timed=read(TRIAL/'mr06/timing.json')
    return dict(rolls=len(played['rolls']),roll_sizes=Counter(len(r[0]) for r in played['rolls']),
                three_key_rolls=len(triplets), turns=len(played['diminutions']),
                relative_rank_orderings=len({tuple(r[0]) for r in played['rolls']}),
                previous_positions=len(positions), train_positions=len(train), repeated_positions=sum(
                    (r['work'],r['player'],r['take'],r['position']) in positions for r in train),
                prior_triplet_same_first_attack_order_and_timing=overlap,
                train_sources=len(input_ids), independent_new_takes=0,
                training_kinds=Counter(r['kind'] for r in train), training_works=len({r['work'] for r in train}),
                train_player_count=len({r['player'] for r in train}), all_grips=len(records),
                mr04_rows={k:sum(len(x) for x in g[k]) for k in ('single','crush','return')},
                mr01_shapes=sum(len(rows) for rows in timed['shapes'].values()),
                mr09_corpus=len(read(TRIAL/'mr06/rules09.json')['corpus']))


def scans():
    p=ROOT/'local/micro-data'
    src=read(p/'scan-sources.json')
    checks=read(p/'scan-audit.json')
    series=source(p/'scan.jsonl')
    assert digest(series)==checks['sha256']
    assert HASHES['local/micro-data/scan-sources.json']==checks['sources_sha256']
    old=read(WORK/'timing20/timing.json')
    ext=read(WORK/'timing20/external.json')
    all_sources={r['sha256'] for r in src.values()}
    old_sources={r['sha256'] for r in (*old['sources'].values(),*ext['sources'].values())}
    assert old_sources<=all_sources
    rows=[json.loads(x) for x in series.splitlines()]
    for r in rows:
        assert r['split']==src[r['track']]['split']
    def uid(r):
        return (r['track'], round(r['onset']*200), tuple(r['keys']), tuple(round(t*200) for t in r['gaps']))
    prior={uid(r) for r in old['rows'] if r['split']=='train'}
    def part(items):
        return dict(rows=len(items), unique=len(set(map(uid,items))), tracks=len(set(r['track'] for r in items)),
                    artists=len(set(r['player'] for r in items)), exact_previous_train=len(prior&set(map(uid,items))))
    return dict(sources=len(src), unique_track_hashes=len(all_sources), unique_v20_sources=len(old_sources),
                sources_beyond_v20=len(all_sources-old_sources), new_to_project=0,
                artist_names=len({s['player'] for s in src.values()}), seconds=checks['seconds'],
                all_rows=len(rows), previous_v20_train=len(prior),
                training_core=part([r for r in rows if r['split']=='train' and r['tier']=='core']),
                training_exploratory=part([r for r in rows if r['split']=='train' and r['tier']!='core']),
                all_core=sum(r['tier']=='core' for r in rows),
                license_index='local/micro-data/scan-sources.json, see player/SOURCES.md and pretrain/microrhythm/README.md')


if __name__ == '__main__':
    from pprint import pprint
    results=dict(instrument=instruments(), gestures=openings(), recordings=scans())
    pprint(results)
    (HERE/'inventory.json').write_text(json.dumps(dict(**results,inputs=HASHES),indent=1,sort_keys=True)+'\n')

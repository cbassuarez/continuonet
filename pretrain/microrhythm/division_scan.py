"""Extract short upper runs from the offline MR01 peak ledger.

Run .venv/bin/python -B pretrain/microrhythm/division_scan.py
No audio collection, source rewrites, beat inference or learned parameters.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median

from ornament_scan import ROOT, WORK, CACHE, OUT as DATA, digest, dominant, load, peaks

OUT = ROOT / 'local/rhythm/micro-10/runs'
SPLITS = ('train', 'dev', 'test', 'external')


def read(piece, source):
    if source['group']=='magna':
        path = CACHE/(piece+'.json')
        assert digest(path)==source['regenerated_sha256']
        raw = load(path)
        assert raw['signature']['sha256']==source['sha256']
        assert raw['signature']['seconds']==source['scan_seconds']
        return raw['events']
    path = WORK/source['scan']
    assert digest(path)==source['scan_sha256']
    raw = load(path)
    assert raw['sha256']==source['sha256'] and raw['seconds']==source['scan_seconds']
    return list(peaks(raw['events']))


def line(raw):
    """Tag upper-register attacks, keeping competing events as hard boundaries."""
    events = list(dominant(raw))
    ts = [e[0] for e in events]
    for i,(t,p,w,b) in enumerate(events):
        neighbors = range(bisect_left(ts,t-.032),bisect_right(ts,t+.032))
        clear = p>=55 and all(j==i or events[j][1]<=p-5 for j in neighbors)
        yield t,p,w,clear,len(neighbors)==1


def candidates(events,i):
    first = events[i]
    if not first[3]:
        return
    path = [first]
    gaps, turn, direction = [], 0, 0
    for j in range(i+1,len(events)):
        if len(gaps)>=10:
            return
        t,p,w,clear,solo = events[j]
        prev = path[-1]
        gap = round(t-prev[0],5)
        if gap>.30:
            return
        delta=p-prev[1]
        if delta<=-5:
            continue
        if not clear or gap<.05 or abs(delta) not in (1,2):
            return
        if delta*direction<0:
            # Require a sustained direction on both sides of a single turn.
            if turn or len(gaps)<2:
                return
            turn=len(gaps)
        direction=delta
        path.append(events[j])
        gaps.append(gap)
        if len(gaps)<4 or turn and len(gaps)-turn<2:
            continue
        pitches=[e[1] for e in path]
        strength=median(e[2] for e in path)
        if max(pitches)-min(pitches)>=5 and median(gaps)<=.185 and strength>=.80:
            yield dict(time=first[0],pitches=pitches,gaps=gaps.copy(),turns=int(bool(turn)),
                       confidence=round(strength,5),solo_fraction=round(sum(e[4] for e in path)/len(path),4))


def detect(raw,blocked=()):
    events=list(line(raw))
    options=[r for i in range(len(events)) for r in candidates(events,i)]
    used=list(sorted(blocked))
    output=[]
    for r in sorted(options,key=lambda x:(-len(x['gaps']),-x['solo_fraction'],-x['confidence'],x['time'])):
        a=r['time']
        z=round(a+sum(r['gaps']),5)
        i=bisect_left(used,(a,))
        if i and used[i-1][1]+.024>=a or i<len(used) and used[i][0]<=z+.024:
            continue
        used.insert(i,(a,z))
        output.append(r)
    return sorted(output,key=lambda x:x['time'])


def check():
    def fixture(keys,gaps=None,extra=(),blocked=()):
        t=.0025
        data=[]
        for p,g in zip(keys,(gaps or [.1]*(len(keys)-1))+[0],strict=True):
            data.append((t,p,.90,.3))
            t+=g
        return detect(sorted(data+list(extra)),blocked)
    scale=[60,62,64,65,67]
    for gaps in [[.2,.115,.06,.145],[.06,.115,.20,.145],[.10]*4]:
        assert fixture(scale,gaps)[0]['gaps']==gaps
    assert fixture(scale+[65,64])[0]['turns']==1
    assert not fixture([60,62]*6)
    assert not fixture([60,62,64,62,60])
    assert not fixture(scale,extra=[(.1575,71,.9,.3)])
    assert not fixture(scale,blocked=[(.25,.39)])
    assert len(fixture(scale,extra=[(.1575,48,.9,.3)]))==1
    assert len(fixture(list(range(59,83))))==2


def build():
    check()
    OUT.mkdir(parents=True,exist_ok=True)
    audit=load(DATA/'scan-audit.json')
    assert audit['sources_sha256']==digest(DATA/'scan-sources.json')
    assert audit['sha256']==digest(DATA/'scan.jsonl')
    records=load(DATA/'scan-sources.json')
    held={r['player'] for r in records.values() if r['split']=='external'}
    for piece,marks in load(DATA/'french-audit.json')['sources'].items():
        assert records[piece]['sha256']==marks['audio'] and records[piece]['player'] in held
    assert len({r['sha256'] for r in records.values()})==len(records)==697
    blocked=defaultdict(list)
    with (DATA/'scan.jsonl').open() as f:
        for line_text in f:
            r=json.loads(line_text)
            if r['kind']!='return':
                blocked[r['track']].append((r['onset'],round(r['onset']+sum(r['gaps']),5)))
    split_of={}
    for s in records.values():
        assert s['instrument']=='harpsichord' and s['license']
        split='external' if s['player'] in held else s['split']
        assert split==split_of.setdefault(s['player'],split)
    rows=[]
    seen=set()
    ledger={}
    for i,piece in enumerate(sorted(records,key=lambda k:(SPLITS.index(split_of[records[k]['player']]),k)),1):
        s=records[piece]
        split=split_of[s['player']]
        info=ledger[piece]=dict(player=s['player'],split=split,original_split=s['split'],rows=0,duplicates=0)
        last=-1
        for r in detect(read(piece,s),blocked[piece]):
            assert last+.024<r['time']
            last=round(r['time']+sum(r['gaps']),5)
            assert last<=s['scan_seconds']
            assert all(abs(g*200-round(g*200))<1e-5 for g in r['gaps'])
            assert 4<=len(r['gaps'])==len(r['pitches'])-1<=10
            signature=(tuple(r['pitches']),tuple(r['gaps']))
            if signature in seen:
                info['duplicates']+=1
                continue
            seen.add(signature)
            r.update(piece=piece,player=s['player'],split=split,source_group=s['group'])
            rows.append(r)
            info['rows']+=1
        if i%150==0:
            print(i,piece,len(rows),flush=True)
    assert len(rows)>0
    with (OUT/'rows.jsonl').open('w') as f:
        for r in rows:
            print(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')),file=f)
    print(Counter(r['split'] for r in rows))
    (OUT/'ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=1)+'\n')


def acoustic_check(rows,sources):
    """Broadband positive spectral flux, independent of the pitch templates."""
    import numpy as np
    import subprocess

    groups=defaultdict(list)
    for r in rows:
        if r['split']=='train':
            groups[r['player']].append(r)
    checks=[]
    for player,group in sorted(groups.items()):
        for i in sorted({0,len(group)//2,len(group)-1}):
            r=group[i]
            src=sources[r['piece']]
            path=WORK/src['local_audio']
            assert digest(path)==src['sha256']
            start=max(r['time']-.4,0)
            buf=subprocess.check_output(['ffmpeg','-loglevel','error','-ss',str(start),
                  '-t',str(sum(r['gaps'])+.8),'-i',str(path),'-ar','32000','-ac','1','-f','f32le','-'])
            x=np.frombuffer(buf,dtype='<f4')
            frames=np.lib.stride_tricks.sliding_window_view(x,640)[::32]
            spectrum=np.abs(np.fft.rfft(frames*np.hanning(640),axis=1))[:,30:230]**.6
            rise=np.linalg.norm(np.maximum(spectrum[5:]-spectrum[:-5],0),axis=1)
            mx=np.lib.stride_tricks.sliding_window_view(np.pad(rise,18),37).max(axis=1)
            times=np.flatnonzero((rise==mx)&(rise>2*np.median(rise)))+12.5
            on=1000*(r['time']-start+np.r_[0,np.cumsum(r['gaps'])])
            def hits(shift):
                return sum(int(np.any(np.abs(times-t-shift)<=18)) for t in on)
            checks.append(dict(piece=r['piece'],time=r['time'],attacks=len(on),hits=hits(0),
                               earlier=hits(-30),later=hits(30)))
    return checks


def audit_rows():
    records=load(DATA/'scan-sources.json')
    ledger=load(OUT/'ledger.json')
    rows=[json.loads(line) for line in (OUT/'rows.jsonl').read_text().splitlines()]
    checks=acoustic_check(rows,records)
    last={}
    players={}
    signatures=set()
    for r in rows:
        assert r['split']==players.setdefault(r['player'],r['split'])
        piece=r['piece']
        assert r['player']==records[piece]['player']
        assert last.get(piece,-1)+.024<r['time']
        last[piece]=round(r['time']+sum(r['gaps']),5)
        p,g=r['pitches'],r['gaps']
        signatures.add((tuple(p),tuple(g)))
        steps=[y-x for x,y in zip(p,p[1:])]
        turns=[i for i in range(1,len(steps)) if steps[i]*steps[i-1]<0]
        assert 4<=len(g)<=10 and len(g)==len(steps)
        assert all(abs(x) in (1,2) for x in steps)
        assert len(turns)==r['turns']<=1 and all(2<=i<=len(g)-2 for i in turns)
        assert max(p)-min(p)>=5 and min(p)>=55
        assert min(g)>=.05 and max(g)<=.30 and median(g)<=.185
    assert len(signatures)==len(rows)
    assert sum(s['rows'] for s in ledger.values())==len(rows)
    paths=[DATA/'scan-sources.json', DATA/'scan.jsonl',DATA/'french-audit.json',
           Path(__file__),Path(__file__).with_name('ornament_scan.py'),OUT/'rows.jsonl',OUT/'ledger.json']
    audit=dict(sha256={str(p.resolve().relative_to(ROOT)):digest(p) for p in paths},
               sources=len(ledger),empty=sum(not v['rows'] for v in ledger.values()),
               duplicates=sum(v['duplicates'] for v in ledger.values()),transients=checks)
    table=[]
    for split in SPLITS:
        group=[r for r in rows if r['split']==split]
        tracks=[s for s in ledger.values() if s['split']==split]
        counts=audit[split]=dict(scanned=len(tracks),pieces=len({r['piece'] for r in group}),
              players=Counter(r['player'] for r in group),runs=len(group),gaps=sum(len(r['gaps']) for r in group),
              lengths=Counter(len(r['gaps']) for r in group),turns=Counter(r['turns'] for r in group))
        table.append(f"| {split} | {len(tracks)} | {counts['pieces']} | {len(counts['players'])} | {len(group)} | {counts['gaps']} | {counts['turns'][1]} |")
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n')
    def total(key):
        return sum(r[key] for r in checks)
    document=f"""# Recorded harpsichord runs

{len(rows):,} non-overlapping upper-line candidates. Each row gives seconds from the recording start in `time`, approximate sounding MIDI keys relative to A440 in `pitches`, and the measured seconds between successive attacks in `gaps`. There is one more pitch than gap. These are hypotheses from mixed recordings, without a beat, score value, articulation or ornament label.

| Split | Scans | Recordings with runs | Players with runs | Runs | Gaps | Runs with a bend |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

## Selection

1. Use the MR01 ledger of 697 distinct harpsichord recordings and its original peak tables. Verify table hashes. For Magnatune reuse its cached peaks with the last 35 seconds cut for spoken credits. No new recordings or previously excluded sources enter. Detector times are spaced by 5 ms. The inherited gates require strength ≥0.53, balance ≥0.05 and at least 77% of the maximum within 24 ms. Within 32 ms and three semitones the strongest peak wins.
2. Require all selected attacks at MIDI 55 or higher and no other surviving peak within 32 ms except one or more at least five semitones below. A still lower register may move independently between attacks. An intervening higher or nearby attack breaks the path. `solo_fraction` measures how often no other surviving peak occurred within 32 ms. `confidence` is median detector strength, with a minimum of 0.80. Neither measures the probability of a correct transcription.
3. Require 4–10 steps of one or two semitones, at least five semitones of range, and at most one change of direction with two steps or more on each side. Exclude spans of all MR01 four-or-more-attack alternations, turns and switches, including exploratory cases. Short returns can occur as part of a longer line. Apply the same 50–300 ms bounds to every gap and a median ceiling of 185 ms. No condition selects the order of long and short gaps.
4. Prefer the longest qualifying sequence, then more isolated attacks, higher strength and earlier start. Keep more than 24 ms between accepted spans. Reject exact pitch-and-gap duplicates across the collection in train, dev, test, external order ({audit['duplicates']} removed). Repeated musical passages can remain. {audit['empty']} recordings contributed no rows.

## Checks and reuse

The MR01 performer split is retained with all six David Joseph Stith recordings kept external, including four formerly available for training. Robert Schröter and María Cueva Méndez also stay external. No performer crosses splits. A piece here means a recording, so different recordings of a composition may cross splits. Use only train for fitting. Dev is dominated by Colin Booth. Report player-balanced comparisons.

As a timing check, the first, middle and last retained rows per training player in file order ({len(checks)} runs) were compared with independent broadband spectral rises in the source audio. {total('hits')} of {total('attacks')} attacks matched within 18 ms, compared with {total('earlier')} at −30 ms and {total('later')} at +30 ms. This tests local attack evidence only. Another part can supply that transient. Octave aliases, tuning, missing attacks and voice switches can produce false runs. The detector truncates longer chains and can favour particular endpoints. A run can be ordinary written passagework. It cannot by itself establish inequality, diminution intent or tempo.

[Rows](rows.jsonl) · [all recording IDs and original splits](ledger.json) · [checksums, counts and timing check](audit.json). Join `piece` to the [MR01 source ledger](../../../micro-data/scan-sources.json) for player, work, source link, licence, audio hash and peak provenance. Retain all source restrictions and attribution, including noncommercial and share-alike terms where applicable. No audio is copied here.

Rebuild from the checkout with `.venv/bin/python -B pretrain/microrhythm/division_scan.py`. Requires the MR01 cache and source workspace, NumPy and ffmpeg. Append `--audit-only` to verify existing rows without replacing them.
"""
    (OUT/'README.md').write_text(document)
    print(document)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit-only',action='store_true')
    if not parser.parse_args().audit_only:
        build()
    audit_rows()

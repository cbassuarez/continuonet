"""Freeze a score partition, then replay and select individual local listening judgments."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from store import compatible_session, heard, validate_lassos

SPLITS = ('development', 'holdout')
FILES = ('runs', 'labels', 'eligible', 'retractions')
ADAPTER = ('checkpoint.json', 'bridge.py', 'organ_return.py', 'audio.js', 'map.mjs')
IDENTITY = ('runId', 'revision', 'model', 'checkpoint', 'player', 'source')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'Repeated JSON key')
    return obj


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()


def digest(data):
    return sha256(data).hexdigest()


def decode(data):
    obj = json.loads(data, object_pairs_hook=unique)
    encode(obj)  # Reject nonfinite floats, including overflow.
    return obj


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def contour(notes):
    """One score shape across tempi, seeds, octave displacement, key and figuring."""
    require(notes and isinstance(notes, list), 'Missing score notes')
    rhythm, pitches = [], []
    for note in notes:
        require(positive(note['dur']), 'Invalid duration')
        d = Fraction(str(note['dur']))
        if not rhythm:
            unit = d
        step = None if note.get('rest') else note['step']
        if step is not None:
            require(type(step) is int, 'Invalid pitch')
            pitches.append(step)
        rhythm.append([step, str(d / unit)])
    require(pitches, 'Empty bass')
    shape = [[None if s is None else (s - pitches[0]) % 7, d] for s, d in rhythm]
    motion = ''.join(str((b - a) % 7) for a, b in zip(pitches, pitches[1:]))
    return digest(encode(shape)), motion


def parse(text, silent=()):
    notes = []
    for token in text.replace('|', ' ').split():
        match = re.fullmatch(r'(r|[A-G][b#]?[0-9])(?::[^ ]+)?\*([0-9.]+)', token)
        require(match, 'Expected written bass tokens including durations')
        name, d = match.groups()
        rest = name == 'r' or len(notes) in silent
        step = None if rest else 'CDEFGAB'.index(name[0]) + 7 * int(name[-1])
        notes.append(dict(rest=rest, step=step, dur=float(d)))
    return notes


def check_score(run):
    # Rests travel as silenced notes. Only the final segment carries the
    # actual finish instead of a two-note preview of the next round.
    piece = run['piece']
    step = run['segments'][-1]
    cfg = step['input']
    text = cfg['text'] + ' ' + (cfg.get('finish') or '') if step['last'] else cfg['text']
    notes = parse(text, cfg.get('silent', []))
    body = piece['notes'] if step['last'] else piece['notes'][:run['count']]
    written = [(None if n.get('rest') else n['step'], n['dur']) for n in body]
    require([(n['step'], n['dur']) for n in notes] == written
            and cfg['instrument'] == piece['instrument'] and cfg['key'] == piece['key'],
            'Displayed score disagrees with issued bass')


def related(left, right):
    # A whole short excerpt, or eight consecutive pitches on both sides.
    size = min(len(left), len(right), 7)
    return any(left[i:i+size] in right for i in range(len(left)-size+1))


def freeze(catalog, adapter, custom=False, *, lasso=False):
    """Only declared basses and trusted adapter files are visible at this point."""
    assignments, motions = {}, []
    for group in catalog:
        require(set(group) == {'work', 'split', 'basses'}, 'Unexpected catalogue field')
        work, split = group['work'], group['split']
        require(isinstance(work, str) and work.strip() == work and work and split in SPLITS
                and group['basses'] and isinstance(group['basses'], list), 'Invalid work declaration')
        require(all(a['work'] != work for a in assignments.values()), 'Declare each family once')
        for bass in group['basses']:
            key, motion = contour(parse(bass))
            for owner, prior in motions:
                if owner == work:
                    continue
                require(not related(motion, prior), 'Shared bass or excerpt: consolidate related works before freezing')
            motions.append((work, motion))
            assignments[key] = dict(work=work, split=split)
    require({r['split'] for r in assignments.values()} == set(SPLITS), 'Declare development and held works')
    # Treat all custom material as one development work. This prevents
    # unknown variants from inflating the independent-work count.
    if custom:
        require(not any(v['work']=='custom' for v in assignments.values()), 'Reserved work name')
    schema = dict(version=2, lasso=True) if lasso else dict(version=1)
    return dict(**schema, custom=custom, createdAt=datetime.now(timezone.utc).isoformat(),
                scores=assignments, motions=motions,
                adapter={k: digest((adapter/k).read_bytes()) for k in ADAPTER})


def lines(rows):
    return b''.join(encode(r) + b'\n' for r in rows)


def snapshot(root):
    raw = {k: (root/(k+'.jsonl')).read_bytes() for k in FILES}
    return {k: [decode(s) for s in data.splitlines()] for k, data in raw.items()}, raw


def current(data):
    """Independently reconcile all tables before applying any example filters."""
    runs, targets, marks, counts = {}, {}, {}, defaultdict(Counter)
    for row in data['runs']:
        uid, run = row['runId'], row['run']
        require(str(UUID(uid)) == uid and uid not in runs and type(row['revision']) is int
                and row['revision'] >= 0, 'Duplicate run, mixed revisions or bad ID')
        require(row['source'] == run['source'] in ('generated', 'replay')
                and positive(run['length']) and row['length'] == run['length']
                and type(run['heardUntil']) in (int, float) and 0 <= run['heardUntil'] <= run['length'],
                'Inconsistent run or playback')
        runs[uid] = row
        for t in run['targets']:
            ref = uid, t['id']
            require(ref not in targets and t['kind'] in ('measure', 'transition', 'ending', 'lasso')
                    and type(t['start']) in (float, int) and positive(t['end'])
                    and 0 <= t['start'] < t['end'] <= run['length'] + 1e-7
                    and all(type(t[k]) is int and t[k] >= 1 for k in ('round', 'measure')), 'Invalid target')
            targets[ref] = encode(t)
        validate_lassos(run)
    eligible = []
    for label in data['labels']:
        uid, t = label['runId'], label['target']
        ref = uid, t['id']
        require(ref not in marks and targets.get(ref) == encode(t), 'Duplicate or changed target')
        row = runs[uid]
        require(all(encode(row[k]) == encode(label[k]) for k in IDENTITY)
                and encode(label['heardUntil']) == encode(row['run']['heardUntil']), 'Stale label or provenance')
        rating, note = label['rating'], label['note']
        require(rating in (None, 'good', 'bad') and isinstance(note, str)
                and (rating or note.strip()) and label['markedAt'], 'Invalid mark')
        use = bool(rating and row['source'] == 'generated' and heard(t, label['heardUntil']))
        require(label['eligible'] is use, 'Incorrect eligibility')
        if use:
            eligible.append(label)
        marks[ref] = label
        counts[uid].update(marked=1, good=int(rating == 'good'), bad=int(rating == 'bad'),
                           notes=int(bool(note.strip())))
    for uid, row in runs.items():
        require(all(counts[uid][k] == row[k] for k in ('good', 'bad', 'marked', 'notes')), 'Incomplete labels')
    require(sorted(map(encode, eligible)) == sorted(map(encode, data['eligible'])), 'Mixed eligible export')
    for event in data['retractions']:
        uid = event['runId']
        row = runs[uid]
        require(event['eligible'] is False and 0 <= event['previousRevision'] < event['revision'] <= row['revision']
                and all(event[k] == row[k] for k in ('checkpoint', 'model')), 'Invalid retraction')
        if event['revision'] == row['revision']:
            mark = marks.get((uid, event['target']['id']))
            require((mark is None) == event['cleared'] and (mark or {}).get('rating') == event['rating'],
                    'Retracted vote in current revision')
    return runs, eligible


def replay(player, adapter, rows, votes):
    # verify.py returns aggregate counts. Restrict its input to these exact
    # unique runs and votes in an isolated snapshot, then require full coverage.
    if not votes:
        return
    payload = lines(votes)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)/'export'
        folder.mkdir()
        (folder/'runs.jsonl').write_bytes(lines(rows))
        (folder/'eligible.jsonl').write_bytes(payload)
        job = subprocess.run([sys.executable, '-IB', HERE/'verify.py', '--directory', tmp,
                              '--adapter', adapter, '--player', player], capture_output=True)
        require(job.returncode == 0, 'Reader or adapter replay failed')
        report = decode(job.stdout)
    expected = dict(runs=len(rows), eligible=len(votes), export_digest=digest(payload),
                    checkpoint=rows[0]['checkpoint'], adapter=rows[0]['run']['adapter'],
                    scopes=dict(Counter(m['target']['kind'] for m in votes)))
    for k, field in [('keys', 'notes'), ('segments', 'segments'), ('targets', 'targets')]:
        expected[k] = sum(len(r['run'][field]) for r in rows)
    require(all(report[k] == v for k, v in expected.items()), 'Incomplete replay coverage')


def conflict_groups(records):
    """Connected sets of repeated windows and overlapping intervals on identical takes."""
    parent = list(range(len(records)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    spans, first = defaultdict(list), {}
    for i, r in enumerate(records):
        t = r['target']
        if t.get('kind') == 'lasso':
            # Sets may interleave in time. Only the same physical note can join them.
            for idx in t['noteIndices']:
                prev = first.setdefault((r['takeDigest'], idx), i)
                parent[root(i)] = root(prev)
            continue
        spans[r['takeDigest']].append((t['start'], t['end'], i))
        parent[i] = root(first.setdefault(r['windowDigest'], i))
    # Each interval beginning before the furthest active end connects to
    # the same component. Touching endpoints have no overlap.
    for group in spans.values():
        furthest, owner = 0, None
        for start, end, i in sorted(group):
            if start < furthest:
                parent[root(i)] = root(owner)
            if end > furthest:
                furthest, owner = end, i
    groups = defaultdict(list)
    for i in range(len(records)):
        groups[root(i)].append(i)
    return [g for g in groups.values() if len(g) > 1]


def conflicts(records):
    return {i for group in conflict_groups(records) for i in group}


def separate(records, review=None):
    """Keep the single-take evaluation disjoint from private diagnostic groups."""
    groups = conflict_groups(records)
    blocked = {i for group in groups for i in group}
    if review is not None:
        for group in groups:
            items = [records[i] for i in group]
            # Even a transitive connection to a held answer disqualifies
            # an entire group from development review.
            if not all(r['split'] == 'development' for r in items):
                continue
            items.sort(key=lambda r: (r['runId'], r['target']['start'], r['target']['id']))
            review.append(dict(use='development review only', fit=False,
                               judgments=[dict(r, use='context only') for r in items]))
    return [r for i, r in enumerate(records) if i not in blocked], len(blocked)


def completed(run):
    return (all(run.get(k) is True for k in ('finished', 'closed', 'completed'))
            and bool(run['segments']) and run['segments'][-1]['last'] is True and bool(run['notes'])
            and run['heardUntil'] + 1e-7 >= max(run['length'], max(n[2] for n in run['notes'])))


def examples(data, plan, player, adapter, *, review=None):
    pins = {k: digest((adapter/k).read_bytes()) for k in ADAPTER}
    lasso = plan['version'] == 2 and plan.get('lasso') is True
    require(lasso or (plan['version'] == 1 and 'lasso' not in plan), 'Unsupported plan')
    require(plan['adapter'] == pins, 'Adapter changed since plan')
    meta = decode((adapter/'checkpoint.json').read_bytes())
    require(meta['training'] is True and meta['bridge'] == pins['bridge.py']
            and meta['model'] == digest(player.with_suffix('.zip').read_bytes()), 'Unexpected player or bridge')
    runs, votes = current(data)
    work, prior = {}, set()
    cutoff = datetime.fromisoformat(plan['createdAt'])
    # Retire earlier exposures, including a fragment with a different rhythm.
    for uid, row in runs.items():
        notes = row['run']['piece'].get('notes')
        if not notes:
            work[uid] = None
            continue
        shape, motion = contour(notes)
        work[uid] = plan['scores'].get(shape)
        if not work[uid] and plan.get('custom'):
            held = {v['work'] for v in plan['scores'].values() if v['split']=='holdout'}
            # Unlisted variations of reserved works never become training
            # material. Keep sparse scores with too little motion out too.
            if len(motion)>=3 and not any(owner in held and related(motion, other)
                                           for owner, other in plan['motions']):
                work[uid] = dict(work='custom',split='development')
        if datetime.fromisoformat(row['createdAt']) < cutoff:
            prior.update(owner for owner, other in plan['motions'] if related(motion, other))
    selected, keep = {}, []
    for vote in votes:
        if (vote['target']['kind'] == 'lasso') != lasso:
            continue
        uid = vote['runId']
        row, group = runs[uid], work[uid]
        run = row['run']
        if not group or (group['split'] == 'holdout' and group['work'] in prior):
            continue
        if min(datetime.fromisoformat(row['createdAt']), datetime.fromisoformat(vote['markedAt'])) < cutoff:
            continue
        if not compatible_session(run.get('session'), meta['session']):
            continue
        require(row['checkpoint'] == meta['checkpoint'] and row['model'] == meta['model']
                and row['player'] == meta['source'] and run['adapter'] == meta['bridge'], 'Run identity mismatch')
        if vote['target']['end'] > run['heardUntil'] + 1e-7:
            continue
        if (vote['target']['scope'] if lasso else vote['target']['kind']) == 'ending' and not completed(run):
            continue
        steps = run['segments']
        seeds = [v for step in steps for v in (step['seed'], step['input']['seed'])]
        require(steps and all(type(s) is int for s in seeds), 'Unissued take')
        if 531607 in seeds or run['piece'].get('seed') == 531607:
            continue
        check_score(run)
        selected[uid] = row
        keep.append(vote)
    replay(player, adapter, list(selected.values()), keep)
    require(all(digest((adapter/k).read_bytes()) == pins[k] for k in ADAPTER), 'Adapter changed during replay')
    records = []
    for vote in keep:
        uid, t = vote['runId'], vote['target']
        row = selected[uid]
        run = row['run']
        instrument = run['piece']['instrument']
        start, end = t['start'], t['end']
        if lasso:
            selected_notes = [run['notes'][i] for i in t['noteIndices']]
            window = [instrument, list(zip(t['noteIndices'], selected_notes))]
        else:
            timed = [[m, round(max(a-start, 0)*1e6), round((min(b, end)-start)*1e6), rank]
                     for m, a, b, rank in run['notes'] if a < end and b > start]
            window = [instrument, round((end-start)*1e6), sorted(timed)]
        record = dict(work[uid], **{k: vote[k] for k in IDENTITY}, adapter=run['adapter'], session=run['session'],
                      use='single-take evaluation', takeCompleted=completed(run), targetCompleted=True,
                      target=t, rating=vote['rating'], markedAt=vote['markedAt'], heardUntil=run['heardUntil'],
                      runDigest=digest(encode(row)), labelDigest=digest(encode(vote)),
                      seeds=[s['seed'] for s in run['segments']],
                      takeDigest=digest(encode([instrument, run['notes'], run['length']])),
                      windowDigest=digest(encode(window)))
        if lasso:
            record.update(use='one lasso judgment', selectedNotes=selected_notes)
        records.append(record)
    return separate(records, review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest='command')
    lock = sub.add_parser('plan')
    lock.add_argument('--catalog', type=Path, required=True)
    lock.add_argument('--custom-development',action='store_true',
                      help='Group unlisted basses as one development work, except close matches to held works')
    lock.add_argument('--lasso', action='store_true',
                      help='Freeze a separate version 2 plan for exact lasso note groups only')
    prep = sub.add_parser('prepare')
    prep.add_argument('--directory', type=Path, required=True)
    prep.add_argument('--player', type=Path, required=True)
    prep.add_argument('--plan', type=Path, required=True)
    prep.add_argument('--digest', required=True)
    for p in (lock, prep):
        p.add_argument('--adapter', type=Path, required=True)
        p.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'plan':
        payload = encode(freeze(decode(args.catalog.read_bytes()), args.adapter, args.custom_development, lasso=args.lasso)) + b'\n'
        with args.out.open('xb') as f:
            f.write(payload)
        print(digest(payload))
        return
    payload = args.plan.read_bytes()
    require(digest(payload) == args.digest, 'Plan changed')
    root = args.directory/'export'
    data, raw = snapshot(root)
    review = []
    rows, overlaps = examples(data, decode(payload), args.player.resolve(), args.adapter.resolve(),
                              review=review)
    require(snapshot(root)[1] == raw, 'Export changed during preparation')
    args.out.mkdir(mode=0o700)
    for split in SPLITS:
        group = [r for r in rows if r['split'] == split]
        (args.out/(split+'.jsonl')).write_bytes(lines(group))
    diagnostics = lines(review)
    (args.out/'review').mkdir(mode=0o700)
    (args.out/'review'/'overlaps.jsonl').write_bytes(diagnostics)
    receipt = dict(plan=args.digest, inputs={k: digest(v) for k, v in raw.items()},
                   reviewGroups=len(review), reviewJudgments=sum(len(g['judgments']) for g in review),
                   reviewDigest=digest(diagnostics),
                   current=len(data['labels']), eligible=len(data['eligible']),
                   overlappingOrRepeated=overlaps, kept=len(rows))
    (args.out/'receipt.json').write_bytes(encode(receipt) + b'\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()

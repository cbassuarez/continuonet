"""Private, loopback-only ContinuoNet listening feedback.

From the repository root, run .venv/bin/python -B dev/training/store.py export.
The private export/ directory contains UTF-8 JSONL files joined by runId and
revision. runs.jsonl holds the exact latest score, settings and performance.
labels.jsonl holds current marks with target, rating, note, markedAt and
eligible. Only eligible.jsonl includes exclusively rated, heard, generated
targets. retractions.jsonl records superseded ratings and cleared marks for
audit, never as examples. Rebuild training inputs from each complete export.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import UUID

DEFAULT = Path(__file__).resolve().parents[2] / 'local/training'
LIMIT = 8 * 1024 * 1024
PREFIX = '/api/training/'


def encode(value):
    return json.dumps(value, separators=(',', ':'), allow_nan=False, sort_keys=True)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate field')
    return obj


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run_id(value):
    require(isinstance(value, str) and str(UUID(value)) == value, 'Invalid runId')
    return value


def seconds(x):
    return type(x) in (int, float) and 0 <= x < float('inf')


def validate(data):
    require(isinstance(data, dict), 'Expected a snapshot')
    run_id(data.get('runId'))
    rev = data.get('revision')
    require(type(rev) is int and 0 <= rev < 2**53, 'Invalid revision')
    run = data.get('run')
    require(isinstance(run, dict) and isinstance(run.get('piece'), dict)
            and all(isinstance(run.get(k), list) for k in ('segments', 'notes', 'bass', 'targets'))
            and seconds(run.get('length')) and seconds(run.get('heardUntil', 0))
            and run.get('source') in ('generated', 'replay'), 'Invalid run')
    rounds = run.get('rounds')
    require(isinstance(rounds, list) or (type(rounds) is int and rounds >= 0), 'Invalid rounds')
    ids = set()
    for t in run['targets']:
        require(isinstance(t, dict) and isinstance(t.get('id'), str) and 0 < len(t['id']) <= 256
                and t['id'] not in ids and t.get('kind') in ('measure', 'transition', 'ending')
                and all(type(t.get(k)) is int and t[k] >= 1 for k in ('round', 'measure'))
                and seconds(t.get('start')) and seconds(t.get('end')) and t['end'] > t['start'],
                'Invalid or duplicate target')
        ids.add(t['id'])
    require(isinstance(data.get('marks'), dict), 'Expected full marks map')
    marks = {}
    for key, mark in data['marks'].items():
        require(key in ids and isinstance(mark, dict), 'Invalid mark or unknown target')
        rating, note = mark.get('rating'), mark.get('note', '')
        require(rating in ('good', 'bad', None) and isinstance(note, str) and len(note) <= 8192,
                'Invalid rating or note')
        if rating or note.strip():
            marks[key] = dict(rating=rating, note=note)
    return run, marks


def connect(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(directory / 'training.sqlite3')
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, summary TEXT NOT NULL, snapshot TEXT NOT NULL,
            marked_at TEXT NOT NULL, updated TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS retractions (event TEXT NOT NULL);
    """)
    return db


def summary(data, info, run, marks, created, now):
    ratings = [m['rating'] for m in marks.values()]
    rounds = run['rounds']
    return dict(runId=data['runId'], revision=data['revision'], checkpoint=data['checkpoint'],
                model=info['model'], player=info.get('source'), createdAt=created, updatedAt=now,
                title=run.get('title') or run['piece'].get('title') or '',
                rounds=len(rounds) if isinstance(rounds, list) else rounds,
                length=run['length'], closed=bool(run.get('closed')), source=run['source'],
                good=ratings.count('good'), bad=ratings.count('bad'),
                notes=sum(bool(m['note'].strip()) for m in marks.values()), marked=len(marks))


def save(directory, info, data):
    run, marks = validate(data)
    if data.get('checkpoint') != (info.get('checkpoint') or info['model']):
        return 409, dict(ok=False, error='Checkpoint changed. Reload the player.')
    snapshot = encode(dict(run=run, marks=marks))
    uid = data['runId']
    with closing(connect(directory)) as db, db:
        # Serialize the read/compare/write so late autosaves cannot undo a clear.
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM runs WHERE id=?', (uid,)).fetchone()
        now = datetime.now(timezone.utc).isoformat(timespec='microseconds')
        old_times, old_marks, created = {}, {}, now
        if row:
            old = json.loads(row['summary'])
            rev = old['revision']
            if old['checkpoint'] != data['checkpoint'] or old['model'] != info['model']:
                return 409, dict(ok=False, error='Run belongs to a different model', revision=rev)
            if rev == data['revision'] and row['snapshot'] == snapshot:
                return 200, dict(ok=True, **old)
            if rev >= data['revision']:
                return 409, dict(ok=False, error='Conflicting revision', revision=rev)
            previous = json.loads(row['snapshot'])
            if (old['source'] != run['source'] or
                    previous['run'].get('heardUntil', 0) > run.get('heardUntil', 0)):
                return 409, dict(ok=False, error='Playback history changed', revision=rev)
            old_times, old_marks, created = json.loads(row['marked_at']), previous['marks'], old['createdAt']
            targets = {t['id']: t for t in previous['run']['targets']}
            for key, mark in old_marks.items():
                current = marks.get(key, {})
                if key not in marks or mark['rating'] != current['rating'] or (
                        mark['note'].strip() and not current['note'].strip()):
                    event = dict(runId=uid, checkpoint=old['checkpoint'], model=old['model'],
                                 revision=data['revision'], previousRevision=rev,
                                 target=targets[key], priorRating=mark['rating'],
                                 rating=current.get('rating'), cleared=key not in marks,
                                 retractedAt=now, eligible=False)
                    db.execute('INSERT INTO retractions VALUES (?)', (encode(event),))
        times = {k: old_times[k] if old_marks.get(k) == mark else now for k, mark in marks.items()}
        meta = summary(data, info, run, marks, created, now)
        db.execute('INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?)',
                   (uid, encode(meta), snapshot, encode(times), now))
        return 200, dict(ok=True, **meta)


def dispatch(handler, path):
    server, headers = handler.server, handler.headers
    origin = headers.get_all('Origin', [])
    post = handler.command == 'POST'
    if (server.host != f'127.0.0.1:{server.server_port}' or handler.client_address[0] != '127.0.0.1'
            or headers.get_all('Host') != [server.host]
            or ((post or origin) and origin != ['http://' + server.host])
            or headers.get('Sec-Fetch-Site', 'same-origin') not in ('same-origin', 'none')):
        return 403, dict(ok=False, error='Local requests only')
    if post and path == 'save':
        if headers.get_content_type() != 'application/json' or len(headers.get_all('Content-Type')) != 1:
            return 415, dict(ok=False, error='Expected application/json')
        require('Transfer-Encoding' not in headers and len(headers.get_all('Content-Length', [])) == 1,
                'Expected a single content length')
        length = int(headers['Content-Length'])
        if not 0 < length <= LIMIT:
            return 413, dict(ok=False, error='Invalid snapshot size')
        body = handler.rfile.read(length)
        require(len(body) == length, 'Incomplete snapshot')
        data = json.loads(body.decode('utf-8'), object_pairs_hook=unique)
        return save(server.training_dir, server.info, data)
    if handler.command in ('GET', 'HEAD') and (path == 'runs' or path.startswith('runs/')):
        with closing(connect(server.training_dir)) as db:
            if path == 'runs':
                rows = db.execute('SELECT summary FROM runs ORDER BY updated DESC')
                return 200, dict(ok=True, runs=[json.loads(r[0]) for r in rows])
            uid = run_id(path.removeprefix('runs/'))
            row = db.execute('SELECT summary, snapshot FROM runs WHERE id=?', (uid,)).fetchone()
            if row:
                return 200, dict(ok=True, **json.loads(row[0]), **json.loads(row[1]))
    return 404, dict(ok=False, error='Not found')


def handle(handler):
    """Return False for all non-training routes, leaving them to serve.Handler."""
    if not handler.path.startswith(PREFIX):
        return False
    if handler.command == 'POST':
        handler.close_connection = True
    try:
        status, result = dispatch(handler, handler.path[len(PREFIX):].split('?', 1)[0])
    except (ValueError, TypeError, RecursionError, OverflowError, KeyError):
        status, result = 400, dict(ok=False, error='Invalid listening snapshot or request')
    except (sqlite3.Error, OSError):
        status, result = 503, dict(ok=False, error='Local feedback store unavailable')
    handler.reply(status, encode(result).encode(), 'application/json')
    return True


def export(directory):
    """Read a consistent snapshot. Never infer a rating for an unmarked target."""
    out = directory / 'export'
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(connect(directory)) as db, TemporaryDirectory(dir=out) as tmp:
        db.execute('BEGIN')
        counts = dict(runs=0, labels=0, eligible=0, retractions=0)
        names = {k: Path(tmp) / (k + '.jsonl') for k in counts}
        with (names['runs'].open('w') as runs, names['labels'].open('w') as labels,
              names['eligible'].open('w') as eligible, names['retractions'].open('w') as history):
            for row in db.execute('SELECT * FROM runs ORDER BY id'):
                meta = json.loads(row['summary'])
                snap, times = json.loads(row['snapshot']), json.loads(row['marked_at'])
                run = snap['run']
                runs.write(encode(dict(**meta, run=run)) + '\n')
                counts['runs'] += 1
                identity = {k: meta[k] for k in ('runId', 'revision', 'checkpoint', 'model', 'player', 'source')}
                heard = run.get('heardUntil', 0)
                for target in run['targets']:
                    key = target['id']
                    if key not in snap['marks']:
                        continue
                    mark = snap['marks'][key]
                    use = (mark['rating'] in ('good', 'bad') and run['source'] == 'generated'
                           and target['end'] <= heard + .02)
                    line = encode(dict(**identity, **mark, target=target, markedAt=times[key],
                                       heardUntil=heard, eligible=use)) + '\n'
                    labels.write(line)
                    counts['labels'] += 1
                    if use:
                        eligible.write(line)
                        counts['eligible'] += 1
            for event, in db.execute('SELECT event FROM retractions ORDER BY rowid'):
                history.write(event + '\n')
                counts['retractions'] += 1
        for path in names.values():
            path.replace(out / path.name)
    return counts


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['export'])
    cli.add_argument('--directory', type=Path, default=DEFAULT, help='Private training store root')
    args = cli.parse_args()
    print(args.directory / 'export', export(args.directory))

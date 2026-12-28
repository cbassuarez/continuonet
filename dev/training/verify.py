"""Check local listening examples against their pinned worker inputs and take.

This is a provenance check. Leave all music, free text and choices on this
machine. Run in a fresh process for each reader and adapter combination.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
import serve
from store import DEFAULT, encode, heard, validate_lassos


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def certify(directory, player, adapter):
    folder = directory/'export'
    def rows(name):
        return [json.loads(s) for s in (folder/(name+'.jsonl')).read_text().splitlines()]
    archive, _ = serve.player_archive(player,b'')
    meta = json.loads((player/serve.manifest(player)).read_bytes())
    bridge = (adapter/'bridge.py').read_bytes()
    runs = {r['runId']: r for r in rows('runs') if r['checkpoint']==meta['sha256']
            and r['run']['adapter']==serve.sha(bridge) and r['source']=='generated'}
    eligible = [m for m in rows('eligible') if m['runId'] in runs]
    labels = set()
    for m in eligible:
        uid = m['runId']
        row = runs[uid]
        require(all(m[k]==row[k] for k in ('model','checkpoint','revision','player','source')),
                'Stale label or incorrect model')
        t = m['target']
        ident = uid,t['id']
        require(m['eligible'] and m['rating'] in ('good','bad') and ident not in labels,
                'Unknown or duplicate label')
        labels.add(ident)
        require(any(encode(t) == encode(u) for u in row['run']['targets'])
                and heard(t, row['run']['heardUntil']),
                'Missing playback or target')
    sys.path[:0] = [str(player),str(adapter)]
    os.chdir(player)
    api = {}
    exec(compile(bridge,'bridge.py','exec'),api)
    require(Path(api['reader'].__file__).parent==player, 'Different reader imported')
    checks = []
    for row in runs.values():
        require(row['model']==serve.sha(archive), 'Archive mismatch')
        run = row['run']
        validate_lassos(run)
        require(run['source']=='generated' and run['segments'], 'Missing issued segments')
        readings = []
        for step in run['segments']:
            r = json.loads(api['realize'](json.dumps(step['input'])))
            require('error' not in r and step['seed']==r['seed'], 'Reader refused or changed seed')
            require(r['sha256']==step['sha256'], 'The recorded schedule or MIDI changed')
            if 'trace' in step:
                require(step['trace']==r.get('trace'), 'Different section trace')
            if 'join29' in step:
                require(step['join29']['after']['digest']==r['join29']['after']['digest'],
                        'Different hand history')
            readings.append(r)
        checks.append(dict(run=run,readings=readings))
    jobs = dict(audio=(adapter/'audio.js').read_text(),mapping=(adapter/'map.mjs').read_text(),checks=checks)
    done = json.loads(subprocess.check_output(['node',HERE/'reconstruct.mjs'],text=True,
                                             input=json.dumps(jobs,allow_nan=False)))
    return dict(checkpoint=meta['sha256'], adapter=serve.sha(bridge), runs=len(done),
                segments=sum(x['segments'] for x in done), keys=sum(x['notes'] for x in done),
                targets=sum(x['targets'] for x in done), eligible=len(labels),
                scopes=dict(Counter(m['target']['kind'] for m in eligible)),
                export_digest=hashlib.sha256((folder/'eligible.jsonl').read_bytes()).hexdigest())


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--directory',type=Path,default=DEFAULT)
    cli.add_argument('--player',type=Path,required=True)
    cli.add_argument('--adapter',type=Path,required=True)
    args=cli.parse_args()
    print(json.dumps(certify(args.directory.resolve(),args.player.resolve(),args.adapter.resolve()),indent=2))

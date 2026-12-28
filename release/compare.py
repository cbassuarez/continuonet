"""Compare every keyboard preset at the schedule, MIDI and saved-take boundaries."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'dev'), str(ROOT/'dev/practice')]
import serve
from practice import portable_check as catalog


def check(player, instrument, seed, directory):
    files, _, info = serve.snapshot(catalog.SITE, player, None, whole=True)
    catalog.portable.install(files,serve.edit,recall=(player/'r167/named167.py').is_file())
    modules = {k:files.get('plain/'+k,files[k]).decode()
               for k in ('address.js','music.js','character.js','audio.js','take.js',
                         'source.js','form.js','presets.js','script.js')}
    context = dict(modules=modules,instrument=instrument,seed=seed)
    inputs = catalog.node('portable_check.mjs',context)
    if len(inputs)!=39:
        raise ValueError('Review preset changes')
    work = directory.resolve()
    work.mkdir(exist_ok=True,parents=True)
    sys.path.insert(0,str(player))
    os.chdir(player)
    api = {}
    exec(compile(files['bridge.py'],'bridge.py','exec'),api)
    if Path(api['reader'].__file__).parent != player:
        raise ValueError('Wrong reader')
    rows, readings, times = {}, {}, []
    for title, cfg in inputs.items():
        t = perf_counter()
        result = json.loads(api['realize'](json.dumps(cfg)))
        times.append(round(perf_counter()-t,6))
        if 'error' in result:
            # A verified refusal is a model outcome. Do not relabel it as a
            # successful replay or silently replace it with a different seed.
            if "NoReading: ('No verified reading'," not in result['error']:
                raise ValueError((title,result['error']))
            rows[title] = dict(refused=result['error'], keys=0)
            print('REFUSED',player.name,instrument,seed,title,result['error'][:100],flush=True)
            continue
        take = readings[title] = {k:result[k] for k in ('notes','bass','length')}
        rows[title] = dict(seed=result['seed'], sha256=result['sha256'], keys=len(result['notes']),
                           schedule=serve.sha(json.dumps(take,sort_keys=True).encode()))
    replay = catalog.node('portable_check.mjs',dict(context,readings=readings))
    if set(replay)!=set(readings):
        raise ValueError('Missing replay')
    record = dict(checkpoint=info['checkpoint'],archive=info['model'],adapter=serve.sha(files['bridge.py']),
                  instrument=instrument,seed=seed,seconds=times,rows=rows,replay=replay)
    (work/f'{instrument}-{seed}.json').write_text(json.dumps(record,indent=2)+'\n')
    print(player.name,instrument,seed,len(rows),sum(v['keys'] for v in rows.values()),flush=True)


def compare(player, parent, seeds, directory):
    for seed in seeds:
        for instrument in ('harpsichord','organ'):
            for p in (parent, player):
                out = directory/p.name
                subprocess.run([sys.executable,'-IB',__file__,'--one',str(p),instrument,str(seed),'--out',str(out)],
                               check=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',
                                                   OMP_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1'))
    summarize(player,parent,seeds,directory)


def summarize(player,parent,seeds,directory):
    result = []
    pins = {p:serve.sha(serve.player_archive(p,b'')[0]) for p in (parent,player)}
    for seed in seeds:
        for instrument in ('harpsichord','organ'):
            reports = []
            for p in (parent,player):
                row=json.loads((directory/p.name/f'{instrument}-{seed}.json').read_bytes())
                if (row['archive'],row['seed'],row['instrument'])!=(pins[p],seed,instrument):
                    raise ValueError('Mismatched receipt')
                if set(row['replay'])!={k for k,v in row['rows'].items() if 'refused' not in v}:
                    raise ValueError('Missing successful playback')
                reports.append(row)
            left,right = reports
            diff = [name for name in left['rows'] if left['rows'][name]!=right['rows'].get(name)]
            refusals=[k for k,v in right['rows'].items() if 'refused' in v]
            result.append(dict(seed=seed,instrument=instrument,parent=left['archive'],archive=right['archive'],
                adapter=right['adapter'],same_adapter=left['adapter']==right['adapter'],requests=len(left['rows']),different=diff,
                played=len(right['replay']),refused=refusals,
                replay=left['replay']==right['replay'],keys=sum(r['keys'] for r in right['rows'].values())))
            (directory/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    for instrument in ('harpsichord','organ'):
        failures = [set(r['refused']) for r in result if r['instrument']==instrument]
        if set.intersection(*failures):
            raise ValueError('A preset never played. Review comparison.json.')
    if any(r['requests']!=39 or not r['same_adapter'] or r['different'] or not r['replay'] for r in result):
        raise ValueError('Packaged behavior differs. Review comparison.json.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--parent',type=Path)
    cli.add_argument('--player',type=Path)
    cli.add_argument('--seed',type=int,action='append')
    cli.add_argument('--one',nargs=3,help=argparse.SUPPRESS)
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    if args.one:
        src,kind,seed=args.one
        check(Path(src).resolve(),kind,int(seed),args.out)
    elif args.player and args.parent:
        compare(args.player.resolve(),args.parent.resolve(),args.seed or [71102,71107],args.out.resolve())
    else:
        cli.error('Pass --player and --parent')

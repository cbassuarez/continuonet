"""Replay captured figure requests and the frozen Python adapter, entirely offline."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit

DATA = audit.ROOT/'local/round022'
PALETTE = DATA/'figures/5c20f7b46386/results.json'
PANELS = [DATA/'coverage'/('5c20f7b46386-71102'+s+'.json') for s in ('','-mixed')]
BRIDGE = audit.ROOT/'local/checkpoint/live/bridge.py'


def inputs():
    saved = json.loads(PALETTE.read_text())
    assert not saved['errors']
    items = saved['results']
    assert len(set(r['fig'] for r in items))==36
    assert Counter(r['group'] for r in items)==dict(held=12,signed=12,moving=12)
    for item in items:
        assert item['selection']==item['written']==item['field']==item['fig']
        yield dict(group=item['group'], figure=item['fig'], label=item['label'],
                   flags=item['flags'], config=item['config'])
    for path in PANELS:
        for row in json.loads(path.read_text())['results']:
            c = row['config']
            if c.get('hands') or c.get('silent'):
                yield dict(group='instructions', label=row['name'], config=c)


def check_instructions(c, p, result):
    """Check actual post-edit notes in seconds, not the pre-edit MIDI hash."""
    start, stop = result['bass'], result['bass'][1:]+[result['length']]
    count = len(c['text'].replace('|',' ').split())
    edited = []
    for i,(lo,hi) in enumerate(zip(start,stop,strict=True)):
        slot = i%count if i<count*c['passes'] else count+i-count*c['passes']
        modes = [(a,b,mode) for j,a,b,mode in c.get('hands',[]) if slot==j]
        if slot in c.get('silent',[]):
            modes.append((0,1,'rest'))
        for a,b,mode in modes:
            left, right = lo+a*(hi-lo), lo+b*(hi-lo)
            keys = {m for m,on,off,_ in result['notes'] if on<right-.01 and off>left+.01}
            bass = p['bass'][i][0]
            expected = {'rest':set(), 'solo':{bass}, 'unison':{bass,bass+12}}[mode]
            assert keys==expected, (mode,i,sorted(keys),sorted(expected))
            edited.append(dict(index=i,mode=mode,keys=sorted(keys)))
    assert bool(edited)==bool(c.get('hands') or c.get('silent'))
    return edited


def replay(row, bridge):
    import acoustics11, reader, record
    c = row['config']
    line = c['text']+' '+(c.get('finish') or '')
    flags = bridge.readable(line,c['key'])
    assert flags and all(flags) and flags==row.get('flags',flags)
    model = {k:v for k,v in c.items() if k not in ('tries','hands','silent')}
    row['request'] = audit.digest(model)
    row['declines'] = []
    for delta in range(c['tries']):
        model['seed'] = c['seed']+delta
        try:
            p = reader.round023(**model)
            break
        except reader.NoReading as exc:
            row['declines'].append(dict(seed=model['seed'],reason=str(exc)[-600:]))
    else:
        raise AssertionError('exhausted seeds')
    proof = audit.inspect(model,p)
    assert not set(proof['omitted_actions'])-{'place','spread','resolution'}, 'ornament on omitted slot'
    row.update(seed=proof['seed'],midi=proof['sha256'],hits=proof['hits'],model=proof['model'])
    result = json.loads(bridge.realize(json.dumps(c)))
    assert 'error' not in result, result
    assert result['seed']==model['seed'] and result['sha256']==proof['sha256'], 'model/adapter disagreement'
    sec = record.clock(p)[1]
    assert result['bass']==[sec(t) for _,t,_,_ in p['bass']] and result['length']==sec(p['length'])
    scheduled = [[n['m'],sec(n['on']),sec(n['end']),int(reg)] for n,reg in
                 zip(p['actions'],acoustics11.registered(p),strict=True)]
    notes = result['notes']
    assert notes and all(off>on and reg in (0,1) for _,on,off,reg in notes)
    row['edits'] = check_instructions(c,p,result)
    if row['edits']:
        assert notes!=scheduled, 'edit had no effect'
    else:
        assert notes==scheduled, 'adapter changed an unedited reading'
    row['schedule'] = audit.digest(notes)
    if 'figure' in row:
        assert len(result['bass'])==3
        parts = [s for s in p['structure'] if s['event']==1]
        assert len(parts)==(2 if row['group']=='moving' else 1)
        row['parts'] = []
        for slot in parts:
            t,d,bass = slot['t'],slot['d'],slot['b']
            lo,hi = sec(t),sec(t+d)
            active = {m for m,on,off,_ in notes if on<hi-.01 and off>lo+.01}
            missing = set(slot['must'])-{m%12 for m in active if m>bass}
            assert not missing and bass in active,(slot['text'],missing,active)
            row['parts'].append(dict(text=slot['text'],required=sorted(slot['must']),keys=sorted(active)))


def run(folder):
    manifest = json.loads((folder/'r023/manifest.json').read_text())
    fingerprint = manifest['sha256']
    assert audit.digest(manifest['files'])==fingerprint
    assert all(sha256((folder/k).read_bytes()).hexdigest()==h for k,h in manifest['files'].items())
    sources = {p.name:sha256(p.read_bytes()).hexdigest() for p in (PALETTE,*PANELS,BRIDGE)}
    assert sources['bridge.py']==json.loads(PALETTE.read_text())['manifest']['bridge']
    audit.load(folder)
    spec = spec_from_file_location('frozen_bridge',BRIDGE)
    bridge = module_from_spec(spec)
    spec.loader.exec_module(bridge)
    assert bridge.reader is audit.reader
    rows = list(inputs())
    assert len(rows)==45
    for row in rows:
        try:
            replay(row,bridge)
        except Exception:
            import traceback
            row['error'] = traceback.format_exc(limit=2)[-1000:]
            print(row['label'],row['config']['instrument'],row['error'],flush=True)
    negative = dict(rows[0]['config'],text='C3*1 G2:22*2 C3:53*1')
    assert bridge.readable(negative['text'],negative['key'])==[True,False,True]
    rejected = json.loads(bridge.realize(json.dumps(negative)))
    assert rejected.get('note')==1 and 'error' in rejected, rejected
    good = [r for r in rows if 'error' not in r]
    stats = dict(total=len(rows), passed=len(good), first=sum(not r['declines'] for r in good),
        groups=Counter(r['group'] for r in good), models=Counter(r['model'] for r in good),
        instructions=Counter(e['mode'] for r in good for e in r['edits']),
        explicit_hits=sum(r['hits'] for r in good), distinct_inputs=len({r['request'] for r in good}),
        distinct_midi=len({r['midi'] for r in good}), distinct_schedules=len({r['schedule'] for r in good}),
        invalid_figure=rejected)
    path = audit.OUT/(fingerprint[:12]+'-palette.json')
    path.write_text(json.dumps(dict(package=fingerprint,sources=sources,summary=stats,rows=rows),indent=2)+'\n')
    print(path,json.dumps(stats,indent=2))
    return int(len(good)!=len(rows))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    folder = parser.parse_args().package.resolve()
    audit.OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=audit.OUT) as scratch:
        if folder.is_file():
            with ZipFile(folder) as archive:
                archive.extractall(scratch)
            folder = Path(scratch)
        raise SystemExit(run(folder))

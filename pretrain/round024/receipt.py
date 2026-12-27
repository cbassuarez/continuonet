"""Reconcile model, direct, site and browser measurements from the same local session."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local'


def read(path):
    return json.loads(path.read_bytes())


def receipt(player):
    meta=read(player/'r024/manifest.json')
    identity=meta['sha256']
    files=meta['files']
    assert identity==sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    archive=player.with_suffix('.zip')
    with ZipFile(archive) as z:
        assert len(z.namelist())==len(files)+1
        assert json.loads(z.read('r024/manifest.json'))==meta
        assert all(sha256(z.read(k)).hexdigest()==v and (player/k).read_bytes()==z.read(k)
                   for k,v in files.items())
    runs=[r for p in sorted((LOCAL/'checkpoint').glob('*/checks.json'),key=lambda f:f.stat().st_mtime_ns) if
          (r:=read(p)).get('info',{}).get('checkpoint')==identity]
    if not runs:
        raise ValueError('Run dev/check.mjs against this player first')
    session=runs[-1]
    info=session['info']
    short=info['session'][:12]
    assert sha256(archive.read_bytes()).hexdigest()==info['model']==read(HERE/'bridge.json')['archive']
    assert info['bridge']==read(HERE/'bridge.json')['bridge']
    for name in ('checks','prefix','arrivals','arrivals_fresh','compound','short','reach','fixed','bank/turns'):
        assert read(HERE/(name+'.json'))['model']==player.name,name
    cadences={}
    for label,name in [('4/4','arrivals'),('3/4','arrivals_fresh'),('6/8','compound'),('2/4','short')]:
        report=read(HERE/(name+'.json'))
        summary=report['summary']
        if 'accepted' in summary:
            log=LOCAL/'round024'/(name+'-'+player.name+'.json')
            assert sha256(log.read_bytes()).hexdigest()==report['panel_sha']
            played=summary['accepted']
            exact=played-sum(bool(r.get('faults')) for r in report['failures'])
        else:
            played=sum(r['played'] for r in summary.values())
            exact=sum(r['verified_arrival'] for r in summary.values())
        assert played==96 and exact+len(report['failures'])==played
        cadences[label]=dict(played=played,exact=exact,development=name!='short')
    assert read(HERE/'bridge.json')['against_direct']['unchanged']==175
    assert read(HERE/'checks.json')['physical']['unresolved_exact']==0
    assert read(HERE/'sequence/physical.json')['player']==player.name
    takes=read(HERE/'takes.json')
    sound=read(HERE/'sound.json')
    actual=LOCAL/'round024'/('takes-'+player.name)
    packed=read(actual/'links.json')
    assert packed['checkpoint']==takes['checkpoint']==sound['checkpoint']==identity
    assert sorted(packed['takes'])==sorted(takes['cases'])==sorted(sound['codec'])
    assert packed['maxErrorMs']<=2.500001
    for name,take in takes['cases'].items():
        assert sha256((actual/(name+'.mid')).read_bytes()).hexdigest()==take['sha256']
    palette=read(LOCAL/'round022/figures'/short/'results.json')
    assert palette['manifest']==info and not palette['errors']
    earlier=read(LOCAL/'round023/validation/50e43788b5e3-palette.json')['rows']
    expected={r['figure']:r['midi'] for r in earlier if 'figure' in r}
    items=palette['results']
    assert len(items)==len(expected)==36
    assert {r['fig']:r['sha256'] for r in items}==expected
    assert all(not r.get('error') and all(r['flags']) and r['keys'] for r in items)
    controls={}
    for name in ('Descending tetrachord','Chromatic lament','custom'):
        r=read(LOCAL/'round022/play'/short/(name+'.json'))
        assert r['manifest']==info and not r['errors'] and r['stopped']
        assert r['frames'] and r['notes'] and r['segments']
        controls[name]=dict(sections=len(r['segments']),bass=len(r['bass']),contacts=len(r['notes']),
                            organ=r['organ'],peak_rms=max(f['rms'] for f in r['frames']))
    probes={}
    for r in session['results']:
        if r['name'] in ('major','minor'):
            assert r['midi']==takes['cases']['seventh-'+r['name']]['sha256']
        probes[r['name']]={k:r[k] for k in ('midi','events','drawn','lagMs','Bb','B')}
    assert set(probes)=={'major','minor','organ'}
    return dict(checkpoint=info,bytes=archive.stat().st_size,
        parent_bytes=(LOCAL/'round023/player-50e43788b5e3.zip').stat().st_size,
        figures=Counter(r['group'] for r in items),controls=controls,probes=probes,arrivals=cadences,
        saved=len(takes['cases']),contacts=packed['notes'],rounding_ms=round(packed['maxErrorMs'],6),
        sampled_differences=len(sound['gestures'])+len(sound['contrasts']))


if __name__=='__main__':
    result=receipt(Path(sys.argv[1]).resolve())
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['figures'],result['saved'],result['sampled_differences'])

"""Reconcile the sealed archive, played panels, rendered scores and regenerated interventions."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local'


def load(file):
    return json.loads(file.read_bytes())


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def verify(player,root=HERE,*,extra_sources=None,worker_count=None,accepted_seeds=False):
    report=lambda name:load(root/(name+'.json'))
    version=root.name[-3:]
    namespace='r'+version+'/'
    meta=load(player/(namespace+'manifest.json'))
    identity=meta['sha256']
    archive=player.with_suffix('.zip')
    parity=report('parity/metrics' if version=='025' else 'parity')
    if accepted_seeds:
        # Keep the default retry comparison visible, including every changed response.
        assert version in ('034','036','038')
        fixed=report('accepted')
        assert fixed['retry_results']==digest(root/'parity.json')
        assert fixed['player']==parity['player'] and fixed['pins']==parity['pins']
        parity=fixed
    checks=report('checks')
    assert parity['passed'] and parity['player']['model']==identity
    previous={'033':31,'036':34,'038':36}.get(version,int(version)-1)  # no reader in R032, R035 or R037
    parent=(parity['parent']['archive'] if version=='025'
            else load(root.parent/f'round{previous:03}'/'checks.json')['archive'])
    assert meta['parent_zip']==parent
    assert checks['model']==player.name and checks['archive']==parity['player']['archive']==digest(archive)
    assert sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()==identity
    with ZipFile(archive) as z:
        assert len(z.namelist())==len(meta['files'])+1==parity['player']['members']
        assert json.loads(z.read(namespace+'manifest.json'))==meta
        for k,v in meta['files'].items():
            assert sha256(z.read(k)).hexdigest()==v==digest(player/k)
            if k.startswith(namespace):
                if extra_sources and k in extra_sources:
                    assert sha256(extra_sources[k]).hexdigest()==v
                else:
                    assert digest(root/k[5:])==v
    for name in (('early','ensemble','opening/panel') if version=='025' else ()):
        entry=report(name)
        assert entry['model']==player.name
        assert entry['sha256']==digest(LOCAL/'round025'/(name+'-'+player.name+'.json'))
    takes,sound,worker=map(report,('takes','sound','worker'))
    folder=LOCAL/root.name/('takes-'+player.name)
    packed=load(folder/'links.json')
    assert all(r['checkpoint']==identity for r in (takes,sound,worker,packed))
    assert sorted(packed['takes'])==sorted(takes['cases'])==sorted(sound['codec'])
    assert packed['maxErrorMs']<=2.500001
    for k,v in takes['cases'].items():
        assert v['sha256']==digest(folder/(k+'.mid'))
    for k,v in worker['cases'].items():
        take=takes['cases'][k]
        assert (v['seed'],v['notes'],v['midi'])==(take['seed'],take['contacts'],take['sha256'])
    matched={(r['a'],r['b']) for r in sound['gestures'] if r['pre']<1.e-5 and r['peak']>.001}
    assert all((a,b) in matched for a,b,*_ in takes['probes'])
    assert len(matched)==len(sound['gestures'])
    assert len(worker['cases'])==(worker_count if worker_count is not None else {'025':10,'026':26}[version])
    for r in sound['gestures']:
        for k in ('a','b'):
            case=takes['cases'][r[k]]
            assert case.get('instrument','harpsichord')==r.get('instrument','harpsichord')
    sid=worker['session'][:12]
    lab=LOCAL/'checkpoint'/sid
    debug,plain=load(lab/'checks.json'),load(lab/'plain/checks.json')
    info=plain['info']
    assert debug['info']==info and info['session']==worker['session']
    assert info['bridge']==parity['pins']['bridge'] and info['model']==digest(archive)
    assert info['checkpoint']==identity and info['entry']=='reader.chains'
    probes={}
    for r,q in zip(plain['results'],debug['results'],strict=True):
        assert all(q[k]==r[k] for k in ('name','events','drawn','midi','eventsSHA256'))
        if r['name'] in ('major','minor'):
            assert takes['cases']['seventh-'+r['name']]['sha256']==r['midi']
        probes[r['name']]={k:r[k] for k in ('midi','events','drawn','B','Bb','lagMs')}
    assert set(probes)=={'major','minor','organ'}
    figures=load(LOCAL/'round022/figures'/sid/'results.json')
    assert figures['manifest']==info and not figures['errors']
    previous=load(LOCAL/'round023/validation/50e43788b5e3-palette.json')['rows']
    expected={r['figure']:r['midi'] for r in previous if 'figure' in r}
    items=figures['results']
    assert len(items)==len(expected)==36
    assert {r['fig']:r['sha256'] for r in items}==expected
    assert all(not r.get('error') and all(r['flags']) and r['keys'] for r in items)
    controls={}
    for name in ('Descending tetrachord','Chromatic lament','custom'):
        r=load(LOCAL/'round022/play'/sid/(name+'.json'))
        assert r['manifest']==info and not r['errors'] and r['stopped'] and r['notes']
        controls[name]=dict(sections=len(r['segments']),bass=len(r['bass']),notes=len(r['notes']),
                            peak_rms=max(f['rms'] for f in r['frames']))
    return dict(checkpoint=info,bytes=archive.stat().st_size,controls=controls,probes=probes,
                figures=Counter(r['group'] for r in items),direct=parity['direct']['totals'],
                ordinary=parity['bridge']['counts'],worker=len(worker['cases']),
                arrivals=checks['arrivals' if version=='025' else 'panels'],returns=checks['returns'],saved=len(packed['takes']),
                contacts=packed['notes'],rounding_ms=round(packed['maxErrorMs'],6),
                contrasts=len(matched)+len(sound['contrasts']))


if __name__=='__main__':
    result=verify(Path(sys.argv[1]).resolve())
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['figures'],result['worker'],result['saved'],result['contrasts'])

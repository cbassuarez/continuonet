"""Reconcile one sealed player, actual schedules, source tests and the listening files."""
import sys,json,zipfile,wave
from hashlib import sha256
from pathlib import Path
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round042'
sha=lambda b:sha256(b).hexdigest()
digest=lambda path:sha(path.read_bytes())
load=lambda f:json.loads((D/(f+'.json')).read_bytes())

def main(player):
    routes=load('routes')
    info=routes['info']
    key=info['checkpoint']
    old=load('../round041/receipt')['checkpoint']
    assert all(info[k]==old[k] for k in ('ui','entry','bridge','transportBridge','wholeScoreLimit','release'))
    assert routes['prior']==old['checkpoint'] and routes['count']==210
    assert player.name==info['source'] and info['entry']=='reader.chains'
    meta=json.loads((player/'r042/manifest.json').read_bytes())
    assert meta['parent_zip']==old['model']
    assert meta['sha256']==key==sha(json.dumps(meta['files'],sort_keys=True).encode())
    archive=player.with_suffix('.zip')
    assert digest(archive)==info['model']==load('checks')['archive']==load('continuity')['archive']
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(meta['files'])|{'r042/manifest.json'}
        assert all(sha(z.read(path))==digest(player/path)==h for path,h in meta['files'].items())
    assert digest(player/'r042/memory42.py')==digest(D/'memory42.py')
    assert digest(player/'r027/state.bin')==digest(L.parent/'round041'/old['source']/'r027/state.bin')
    assert load('continuity')['same'] and load('accepted')['passed']
    assert load('accepted')['retry_results']==digest(D/'parity.json')
    worker,takes,audio,route=[load(f) for f in ['worker','takes','sound','route']]
    assert key==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert route['session']==info['session']==worker['session']
    assert set(route['probes'])==set(takes['cases'])==set(audio['jobs']) and len(takes['cases'])==8
    assert not audio['errors']
    assert worker['cases']['return-r042-steps']['midi']==load('cancellation')['sha']==load('results')['steps']['full']['midi']
    for tag,row in takes['cases'].items():
        assert route['probes'][tag]['total']==row['contacts']
        assert digest(L/('takes-'+player.name)/(tag+'.mid'))==row['sha256']
        if 'parts' in row:
            assert audio['jobs'][tag]['entries']==row['parts'] and audio['jobs'][tag]['drift']<1.e-8
    for pair in audio['pairs']:
        s=pair['sound']
        assert s['prefix']<1e-5 and s['difference']>max(.001,100*s['control'])
        if 'lag' in pair:
            a,b=[takes['cases'][name] for name in pair['ids']]
            assert a['memory']['reference']==b['memory']['reference']
            assert set(a['upper'])!=set(b['upper'])
            assert pair['identicalIntervening']>0
    for name,r in audio['files'].items():
        path=L/(name+'.wav')
        assert digest(path)==r['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==2 and w.getframerate()==44100
            assert abs(w.getnframes()/44100-r['duration'])<=.000501
    label=key[:12]
    assert load('guard/'+label+'-guard')['seal']==key
    assert load('transfer/player-'+label)['overall']['returns']==96
    stats=load('results')['complete']['checks']
    assert stats['faults']==stats['previous_faults']==sum(sum(map(bool,v['defects'])) for v in load('faults'))
    summary=dict(checkpoint=info,prior=old['checkpoint'],links=routes['count'],reader='reader.chains',
                 hashes={str(p.relative_to(D)):digest(p) for p in sorted(D.rglob('*')) if p.is_file() and
                         p.name!='receipt.json' and '__pycache__' not in p.parts},
                 audio=audio['files']['continuonet-memory'],exercises=stats)
    (D/'receipt.json').write_text(json.dumps(summary,indent=1)+'\n')
    print(key,routes['count'],stats,summary['audio']['duration'])

if __name__=='__main__':main(Path(sys.argv[1]).resolve())

"""Check R045 or R046 against its parent, the measured performances and the real sampler."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,wave,zipfile

ROOT=Path(__file__).resolve().parents[2]
def sha(data):return sha256(data).hexdigest()
def digest(path):return sha(path.read_bytes())
def read(path):return json.loads(path.read_bytes())

def main(player):
    local=player.parent
    assert local.name in ('round045','round046')
    number=int(local.name[-3:])
    d=ROOT/'pretrain'/local.name
    module='r%03d'%number
    def load(f):return read(d/(f+'.json'))
    routes=load('routes')
    info=routes['info']
    key=info['checkpoint']
    prior='round%03d'%(number-1)
    previous=d.parent/prior/'receipt.json'
    old=read(previous)['checkpoint']
    assert all(info[k]==old[k] for k in ('ui','entry','bridge','transportBridge','wholeScoreLimit','release'))
    assert routes['prior']==old['checkpoint'] and routes['count']==(236 if number==45 else 242)
    assert player.name==info['source'] and info['entry']=='reader.chains'
    manifest=module+'/manifest.json'
    meta=read(player/manifest)
    assert meta['parent_zip']==old['model']
    assert meta['sha256']==key==sha(json.dumps(meta['files'],sort_keys=True).encode())
    archive=player.with_suffix('.zip')
    checks=load('checks')
    passed=load('accepted')
    assert digest(archive)==info['model']==checks['archive']==passed['player']['archive']
    assert passed['passed'] and passed['player']['model']==key
    assert sum(p['played'] for p in checks['panels'].values())==397
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(meta['files'])|{manifest}
        assert z.read(manifest)==(player/manifest).read_bytes()
        assert all(sha(z.read(f))==digest(player/f)==h for f,h in meta['files'].items())
    assert passed['reference']==digest(d.parent/prior/'accepted.json')
    base=ROOT/'pretrain/round045'
    for name in ('turn45.py','fingers45.py','hand45.json'):
        assert digest(base/name)==digest(player/'r045'/name)
    if number==46:
        assert digest(d/'lead/lead46.py')==digest(player/'r046/lead46.py')
    assert not passed['direct']['failures'] and not passed['bridge']['failures']
    assert sum(passed['direct']['totals'][k] for k in ['requests','repertoire'])==185
    assert sum(passed['bridge']['counts'].values())==220
    assert digest(player/'r027/state.bin')==digest(local.parent/prior/old['source']/'r027/state.bin')
    worker,takes,audio,route=[load(f) for f in ['worker','takes','excerpts','route']]
    assert key==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert route['session']==info['session']==worker['session']
    assert set(route['probes'])==set(takes['cases'])
    assert len(audio['windows'])==len(worker['cases'])==takes['workerCount']==(6 if number==45 else 3)
    assert set(worker['cases'])==set(takes['changes'])
    for tag,row in takes['cases'].items():
        probe=route['probes'][tag]
        assert probe['total']==row['contacts']
        assert probe['scheduled']>=probe['expectedThrough'] and probe['drawn']>0
        assert digest(local/('takes-'+player.name)/(tag+'.mid'))==row['sha256']
        if tag in worker['cases']:
            assert row['sha256']==worker['cases'][tag]['midi']
            assert abs(takes['changes'][tag]['bass' if number==45 else 'join']-probe['bass'])<.01
    for item,pair in zip(audio['windows'],takes['memoryPairs'],strict=True):
        assert pair['name']==item['name'] and item['during']>.001
        assert item['plain']<item['planned']<item['lift' if number==45 else 'arrival']
        a,b=[takes['cases'][t] for t in pair['ids']]
        assert a['seed']==b['seed'] and a['sha256']!=b['sha256']
        if number==45:
            assert a['sha256']==b['turn']['reference'] and item['pre']<.001
        else:
            assert a['reading']['bass']==b['reading']['bass'] and len(b['reading']['held'])==1
    links=read(local/'links.json')
    assert links['checkpoint']==key and len(links['takes'])==routes['count']
    assert all(links['takes'][s]==v for s,v in takes['fragments'].items())
    assert all(links['takes'][s]==v for s,v in read(local.parent/prior/'links.json')['takes'].items())
    for name,row in audio['files'].items():
        path=local/(name+'.wav')
        assert digest(path)==row['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==2 and w.getframerate()==audio['sr']==44100
            assert abs(w.getnframes()/44100-row['duration'])<=.000501
    extra={}
    if number==45:
        control=load('control')
        fresh=load('transfer-control')
        assert load('guard/'+key[:12])['seal']==key
        for name,trial in [('control',control),('transfer-control',fresh)]:
            assert trial['archive']==info['model'] and trial['source']==digest(local/(name+'.jsonl'))
        assert control['resampling']['deliveries']==1 and control['counts']['trained']==28
        c=fresh['counts']
        assert c['trained']==c['ordered']==c['ordered_same_midi']==8
        assert c['ordered_same_hand']==6 and c['adjacent']==7
        stats=load('learn/metrics')
        assert stats['eligible'] and stats['source']==digest(d/'learn/split.json')
        assert stats['features']==digest(d/'fingers45.py') and stats['method']==digest(d/'learn/fit.py')
        assert stats['file']['sha256']==digest(d/'hand45.json')
        assert stats['int8']['held']['hits']==348 and not stats['int8']['changed']
        assert stats['local']['held']['hits']==289 and len(stats['levels4']['changed'])==28
        precision=load('precision/replay')
        assert precision['archive']==info['model'] and len(precision['rows'])==8
        assert precision['summary']['g8']['hand_equal']==8
        scale=load('scale/summary')
        assert scale['scores']==digest(d/'scale/scores.json') and len(load('scale/scores')['rows'])==30
        assert scale['selected']['21']==32
        paired=load('transfer/'+player.name+'-results')
        totals=paired['totals'][-1]
        donor=load('transfer/donor-evidence')
        assert paired['pins'][-1]['archive']==donor['archive']==info['model']
        assert totals['whole']==93 and totals['complete']==233 and totals['due']==240
        assert donor['unchanged']==88 and len(donor['indices'])==8
        extra.update(control=c,fit=stats['int8']['held'],weights=stats['file'],paired=totals)
    else:
        guard='guard/'+player.name
        report=load(guard+'-checks')
        assert len(report['rows'])==8 and report['candidate']==player.name
        assert sum(r['retained'] for r in report['rows'].values())==21
        assert sum(r['directions'] for r in report['rows'].values())==15
        isolated=load(guard+'-isolation')
        assert set(isolated)=={'10','77','120','124'}
        assert all(isolated[i]['clean_ordinary'] and isolated[i]['clean_study'] for i in ('10','77'))
        assert all(isolated[i]['old_fresh_wrong_rank_detected'] and not isolated[i]['new_bind_at_slot12']
                   for i in ('120','124'))
        fresh=load('transfer/results')
        assert fresh['pins']['current']['archive']==info['model']
        assert fresh['r046']['whole']==80 and fresh['r046']['complete']==200 and not fresh['changed']
        stats=load('results')
        assert stats['archive']==info['model']
        for name,h in stats['ledgers'].items():assert digest(local/(name+'.jsonl'))==h
        panels=stats['panels']
        assert sum(r['after']['n'] for r in panels.values())==640
        before,after=(sum((Counter(r[k]) for r in panels.values()),Counter()) for k in ('before','after'))
        assert before['miss']==19 and before['wrong']==5 and not after['miss'] and not after['wrong']
        assert before['joins']==after['joins']==1072 and before['marks']==after['marks']==1094
        assert len(stats['changed'])==14 and not any(c['lost'] for c in stats['changed'])
        assert all(c['prior']['errors'] or c['prior']['bad'] for c in stats['changed'])
        assert all(not c['prior']['turn'] for c in stats['changed'])
        support=load('support')
        assert support['source']==digest(d/'results.json') and len(support['details'])==14
        assert support['before']['complete']==17 and support['after']['complete']==36
        assert support['after']['ms80']==27 and support['after']['zero']==7
        assert not support['after']['orphan'] and not support['after']['wrong']
        for pair,case in zip(support['details'],stats['changed'],strict=True):
            assert pair['before']['sha']==case['prior']['midi'] and pair['after']['sha']==case['after']['midi']
            assert all(j['ok'] for j in pair['after']['joins'])
            left=lambda xs:sorted((x['pitch'],x['tick']) for x in xs)
            assert left(pair['lower'][0])==left(pair['lower'][1])
        challenge=load('challenge/results')
        assert challenge['pins']['candidate']['archive']==info['model']
        assert challenge['pins']['prior']['archive']==old['model']
        assert challenge['r045']['declined']==challenge['r046']['declined']==[30]
        assert challenge['paired']['changed']==[20,28] and not challenge['paired']['motions']['lost']
        assert challenge['r046']['complete']==93 and challenge['r046']['due']==96
        extra.update(panels=panels,fresh=fresh['paired'],remaining=stats['remaining'],
                     support=support['after'],challenge=challenge['paired'])
        raw=local.parent/'round022/figures'/info['session'][:12]/'results.json'
        figs=read(raw)
        assert figs['manifest']==info and not figs['errors']
        assert len(set(r['fig'] for r in figs['results']))==len(figs['results'])==36
        assert all(not r.get('error') for r in figs['results'])
        extra.update(figures=Counter(r['group'] for r in figs['results']),figure_report=digest(raw))
    recording='continuonet-'+('turns' if number==45 else 'preparation')
    result=dict(checkpoint=info,prior=old['checkpoint'],parent_receipt=digest(previous),
                links=routes['count'],reader='reader.chains',
                hashes={str(p.relative_to(d)):digest(p) for p in sorted(d.rglob('*')) if p.is_file() and
                        p.name!='receipt.json' and '__pycache__' not in p.parts},
                audio=audio['files'][recording],**extra)
    (d/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(key,routes['count'],number,result['audio']['duration'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

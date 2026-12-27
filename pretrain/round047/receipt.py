"""Cross-check the sealed R047 reader, both validation cohorts and the played notes."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,zipfile,wave
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round047'
def sha(raw):return sha256(raw).hexdigest()
def digest(f):return sha(f.read_bytes())
def read(p):return json.loads(p.read_bytes())
def load(name):return read(D/(name+'.json'))

def main():
    previous=D.parent/'round046/receipt.json'
    old=read(previous)['checkpoint']
    routes=load('routes')
    info=routes['info']
    key=info['checkpoint']
    player=L/info['source']
    assert routes['prior']==old['checkpoint'] and player.name=='player-'+key[:12]
    assert info['entry']=='reader.chains'
    for k in ('ui','entry','bridge','transportBridge','wholeScoreLimit','release'):assert old[k]==info[k]
    archive=player.with_suffix('.zip')
    assert digest(archive)==info['model']==load('checks')['archive']==load('accepted')['player']['archive']
    assert load('accepted')['passed'] and load('accepted')['reference']==digest(previous.parent/'accepted.json')
    assert sum(v['played'] for v in load('checks')['panels'].values())==397
    meta=read(player/'r047/manifest.json')
    assert meta['parent_zip']==old['model'] and meta['sha256']==key==sha(json.dumps(meta['files'],sort_keys=True).encode())
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(meta['files'])|{'r047/manifest.json'}
        assert z.read('r047/manifest.json')==(player/'r047/manifest.json').read_bytes()
        for f,h in meta['files'].items():assert sha(z.read(f))==digest(player/f)==h
    assert digest(player/'r047/bass47.py')==digest(D/'bass47.py')
    prior=read(L.parent/'round046'/old['source']/'r046/manifest.json')['files']
    assert {f for f in meta['files'] if meta['files'][f]!=prior.get(f)}=={
        'reader.py','r024/strokes/strokes24.py','r047/bass47.py'}
    assert set(prior)<=set(meta['files'])
    cases=load('replay/checks')
    assert cases['archive']==info['model'] and cases['ordinary']==39 and cases['requests']==67
    assert cases['whole_and_empty']==106 and cases['matched_takes']==cases['results']['isolated']==66
    assert cases['declined']==['round038-34-21'] and cases['requested_joins']==193
    stream=load('guard/'+key[:12]+'-stream')
    again=load('guard/'+key[:12]+'-reentry')
    assert load('guard/'+key[:12])['player']==key==stream['seal']==again['seal']
    assert len(stream['rows'])==15 and len(stream['rejections'])==7
    assert stream['cancelled_and_reentered'] and again['exact_plain']
    transfer=load('transfer/results')
    assert transfer['R047']['seal']==info['model'] and transfer['R046']['seal']==old['model']
    assert not transfer['ordinary_differences']
    for kind,n in [('main',40),('control',10),('organ',2)]:
        assert transfer['R047'][kind]['isolated']==transfer['R047'][kind]['n']==n
    before=transfer['R046']['main']
    after=transfer['R047']['main']
    assert after['played']==[19,24,25] and before['isolated']==8
    assert before['after']['complete']==14 and after['after']['complete']==64
    assert after['after']['binds']==212 and after['after']['marks']==46
    acoustic=load('acoustic/summary')
    model=load('predict/residual47')
    external=load('acoustic/forecast')
    assert model['source']==acoustic['signals']==digest(D/'acoustic/signals.json')
    assert acoustic['all']['n']==66 and external['source']==digest(D/'acoustic/external.json')
    assert external['model']==digest(D/'predict/residual47.json') and external['shapes']==2
    assert len(external['rows'])==len(after['played'])
    links=read(L/'links.json')
    assert routes['count']==len(links['takes'])==250
    for tag,v in read(L.parent/'round046/links.json')['takes'].items():assert links['takes'][tag]==v
    worker,takes,audio,route=[load(f) for f in ('worker','takes','excerpts','route')]
    assert key==links['checkpoint']==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert route['session']==info['session']==worker['session']
    assert set(worker['cases'])==set(route['probes'])==set(takes['cases'])==set(takes['fragments'])
    assert takes['workerCount']==len(worker['cases'])==8 and len(audio['windows'])==4
    for tag,record in takes['cases'].items():
        probe=route['probes'][tag]
        assert probe['drawn']>0 and probe['scheduled']>=probe['expectedThrough']
        assert probe['total']==record['contacts']==worker['cases'][tag]['notes']
        assert links['takes'][tag]==takes['fragments'][tag]
        assert digest(L/('takes-'+player.name)/(tag+'.mid'))==record['sha256']==worker['cases'][tag]['midi']
    for pair,item in zip(takes['memoryPairs'],audio['windows'],strict=True):
        a,b=pair['ids']
        assert pair['name']==item['name'] and item['pre']<.001<min(item['during'],item['next'])
        assert item['plain']<item['planned']<item['lift']<item['arrival']
        assert takes['cases'][a]['contacts']+2==takes['cases'][b]['contacts']
        assert takes['cases'][a]['seed']==takes['cases'][b]['seed']
        assert abs(takes['changes'][b]['notes'][0][1]-route['probes'][b]['bass'])<.003
    for label,entry in audio['files'].items():
        path=L/(label+'.wav')
        assert digest(path)==entry['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==2 and audio['sr']==w.getframerate()==44100
            assert abs(entry['duration']-w.getnframes()/44100)<=.000501
    raw=L.parent/'round022/figures'/info['session'][:12]/'results.json'
    figs=read(raw)
    assert figs['manifest']==info and not figs['errors']
    assert len(set(r['fig'] for r in figs['results']))==len(figs['results'])==36
    assert all(not r.get('error') for r in figs['results'])
    result=dict(checkpoint=info,prior=old['checkpoint'],parent_receipt=digest(previous),
        links=routes['count'],reader=info['entry'],paired=after['after'],replay=cases['results'],
        figures=Counter(r['group'] for r in figs['results']),figure_report=digest(raw),
        audio=audio['files']['continuonet-bass-turns'],
        hashes={str(f.relative_to(D)):digest(f) for f in sorted(D.rglob('*'))
                if f.is_file() and f.name!='receipt.json' and '__pycache__' not in f.parts})
    (D/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(key,result['links'],result['audio']['duration'])
if __name__=='__main__':main()

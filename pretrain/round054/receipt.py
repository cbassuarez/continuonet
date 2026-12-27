"""Check archive membership, native and browser evidence and actual sampled playback."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,wave,zipfile
HERE=Path(__file__).resolve().parent
def digest(f):return sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())

def check(d):
    n=int(d.name[-3:])
    l=d.parents[1]/'local'/d.name
    old=d.parent/f'round{n-1:03d}'/'receipt.json'
    last=load(old)
    prev=last['checkpoint']
    def doc(name):return load(d/(name+'.json'))
    routes=doc('routes')
    info=routes['info']
    key=info['checkpoint']
    player=l/info['source']
    pack=player.with_suffix('.zip')
    for k in ('entry','ui','bridge','release','transportBridge','wholeScoreLimit'):
        assert info[k]==prev[k]
    assert info['entry']=='reader.chains' and prev['checkpoint']==routes['prior']
    assert digest(pack)==info['model']==doc('compression')['after_sha256']
    manifest=f'r{n:03d}/manifest.json'
    meta=load(player/manifest)
    assert meta['parent_zip']==prev['model'] and len(meta['files'])+1==info['members']
    assert key==meta['sha256']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
    with zipfile.ZipFile(pack) as z:
        assert set(z.namelist())==set(meta['files'])|{manifest}
        assert z.read(manifest)==(player/manifest).read_bytes()
        for name,source in meta['files'].items():
            assert digest(player/name)==source==sha256(z.read(name)).hexdigest()
    model=load(player/'r054/closing54.json')
    assert digest(player/'r054/closing54.json')==digest(HERE/'close/closing54.json')
    assert digest(player/'r054/rhythm54.json')==digest(HERE/'rhythm/rhythm54.json')
    assert model['anchors']==105 and model['three']==27 and 'weights' not in model
    assert abs(sum(model['prior'])-1)<1.e-10
    training=load(HERE/'close/results.json')
    for name,hash_ in training['pins'].items():assert digest(d.parents[1]/name)==hash_
    for i in (4,5):
        stats=training['timing']['post_up3'+str(i)]
        assert stats['new']<stats['old']
    assert training['available']==173
    accepted=doc('accepted/results')
    assert accepted['passed'] and not accepted['failures']
    assert accepted['direct']['n']==185 and accepted['bridge']['n']==220
    assert accepted['player']['archive']==info['model']
    trials=doc('trials/'+player.name)
    assert trials['archive']==info['model']
    if n==54:
        regression=doc('regression/results')['summary']
        assert regression['standard']==397 and not regression['problems']
        assert trials['overall']['n']==318 and len(trials['overlap_losses'])==1
        assert not trials['issues']
        for f in (player/'r054').glob('*.py'):
            if f.name!='support54.py':assert digest(d/f.name)==digest(f)
    else:
        regression=doc('regression')['summary']
        assert regression['count']==397 and regression['restored']==['stress-166','stress-167']
        assert regression['same54']==394 and not trials['losses']
        assert not trials['new']['issues'] and sum(trials['new']['status'].values())==318
        assert trials['new']['support']==dict(held=128,joins=128,legal=128,missing=0,ms80=87)
        phrases=doc('figures/results')
        assert phrases['archive']==info['model'] and phrases['requests']==72
        assert phrases['counts']=={'repeat played':3,'neighbor played':1,
                                   'repeat declined':33,'neighbor declined':35}
        cuts=doc('trials/'+player.name+'-stream')
        assert not cuts['changed'] and cuts['new']['joins']==24
        assert not cuts['new']['held']
        assert digest(d/'guard55.py')==digest(player/'r055/guard55.py')
        assert digest(d/'inside/inside55.py')==digest(player/'r055/inside55.py')
        for name,pin in doc('inside/results')['sources'].items():assert digest(d/'inside'/name)==pin
    live,route,worker,takes,audio=[doc(k) for k in ('live','route','worker','takes','excerpts')]
    book=load(l/'links.json')
    assert routes['count']==len(book['takes'])==last['links']+len(route['probes'])
    assert book['checkpoint']==key==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert live['session']==worker['session']==route['session']==info['session'] and not live['errors']
    assert set(takes['cases'])==set(worker['cases'])==set(takes['fragments'])
    if n==55:
        older=load(HERE/'takes.json')
        assert set(older['cases'])==set(takes['matched'])
        for id in takes['matched']:
            assert takes['fragments'][id]==older['fragments'][id]
            assert takes['cases'][id]['sha256']==older['cases'][id]['sha256']
        for name in ('plain','repeat','neighbor'):
            full=next(r for r in audio['windows'] if r['name']==name and r['kind']=='figures')
            reduced=next(r for r in audio['windows'] if r['name']==name and r['kind']=='inner')
            assert all(full[k]==reduced[k] for k in ('bar','offset','duration'))
    assert len(route['probes'])==len(takes['cases'])-len(takes.get('matched',[]))
    for id,r in takes['cases'].items():
        path=l/('takes-'+player.name)/(id+'.mid')
        assert digest(path)==r['sha256']==worker['cases'][id]['midi']
        assert book['takes'][id]==takes['fragments'][id]
        assert worker['cases'][id]['notes']==r['contacts']
        if id in route['probes']:
            test=route['probes'][id]
            assert test['scheduledExactly'] and test['scheduled']>=test['expectedThrough']
            assert test['drawn']>0 and test['total']==r['contacts'] and abs(test['bass']-r['at'])<=.002501
        else:assert id in takes['matched']
    generated=0
    for id,r in live['cases'].items():
        if id in takes['cases']:
            generated+=1
            assert r['heard'][0]['midi']==takes['cases'][id]['sha256']
            assert all('stroke' not in j['config'] and 'ending' not in j['config'] for j in r['sent'])
        else:
            assert len(r['heard'])>=2 and r['heard'][-1]['closed']
            assert all(a['after']==b['before'] for a,b in zip(r['heard'],r['heard'][1:]))
    assert generated==(8 if n==54 else 12) and len(live['cases'])==generated+3
    raw=l.parent/'round022/figures'/info['session'][:12]/'results.json'
    figs=load(raw)
    assert figs['manifest']==info and not figs['errors']
    assert len({r['fig'] for r in figs['results'] if not r.get('error')})==len(figs['results'])==36
    for name,r in audio['files'].items():
        path=l/(name+'.wav')
        assert digest(path)==r['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==w.getsampwidth()==2 and w.getframerate()==44100
            assert abs(w.getnframes()/44100-r['duration'])<.00051
    for w in audio['windows']:
        assert .02<w['peak']<1
        if 'reference' in w:
            assert w['pre']<.001 and w['after']>.01
            if w['kind']!='endings':assert w['before']>.01
    result=dict(checkpoint=info,prior=prev['checkpoint'],parent_receipt=digest(old),links=routes['count'],
       regression=regression,figures=Counter(r['group'] for r in figs['results']),figure_report=digest(raw),
       native=185,adapter=220,worker=len(takes['cases']),fresh=generated,streams=3,audio=audio['files'],
       hashes={str(f.relative_to(d)):digest(f) for f in sorted(d.rglob('*'))
               if f.is_file() and f.name!='receipt.json' and '__pycache__' not in f.parts})
    (d/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(n,key,result['links'],generated,len(result['audio']))
if __name__=='__main__':check(HERE)

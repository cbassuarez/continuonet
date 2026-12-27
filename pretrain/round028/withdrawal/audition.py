"""Render the first isolated legal neighbor in each panel through the site sampler."""
from pathlib import Path
import json,sys,subprocess
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from offer import ROOT,FROZEN,experiment,reader,g,meta,player,patch,keyaudit,substitution15,legacy06
import record,acoustics11

def load(name):
    return json.loads((HERE/(name+'.json')).read_bytes())

def reading(p,cfg):
    sec=record.clock(p)[1]
    notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
           for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)]
    return dict(rounds=cfg['passes'],length=sec(p['length']),notes=notes,
                bass=[sec(t) for m,t,*_ in p['bass']])

bank=dict(checkpoint=meta['sha256'],takes={})
report=dict(checkpoint=bank['checkpoint'],cases={},comparisons={},probes=[],studyOnly=True)
for name,source,cases in [('original','results',FROZEN['test']),('fresh','confirmation',load('frozen')['cases'])]:
    eligible=[r for r in load(source)['rows'] if r.get('space',{}).get('accepted') and not r['space']['changed_later']]
    if not eligible:
        continue
    case=eligible[0]
    cfg=cases[case['index']]['cfg']
    seen={}
    original=g.prove
    def capture(base,trial,*args):
        original(base,trial,*args)
        seen[sha256(legacy06.encode(trial)).hexdigest()]=trial
    with patch.object(g,'prove',capture),patch.object(g,'plan',lambda *args:experiment(*args,{})):
        reference=reader.chains(**cfg)
    assert sha256(reader.verified28(reference)).hexdigest()==case.get('reference',case.get('midi'))
    trial=seen[case['space']['midi']]
    i=case['slot']
    tags=[]
    for suffix,p in [('ordinary',reference),('entry',trial)]:
        tag=name+'-'+suffix
        tags.append(tag)
        midi=legacy06.encode(p)
        raw=keyaudit.decode(midi)
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,p['fingering']['assignments'])
        take=reading(p,cfg)
        bank['takes'][tag]=dict(config=cfg,take=take)
        t,u=take['bass'][i:i+2]
        report['cases'][tag]=dict(index=case['index'],seed=p['seed'],instrument=p['instrument'],start=t,arrival=u,
            sha256=sha256(midi).hexdigest(),contacts=len(take['notes']),events=len(take['bass']),
            attacks=[n for n in take['notes'] if t<=n[1]<u])
    x,y=[bank['takes'][tag]['take'] for tag in tags]
    assert x['bass']==y['bass'] and x['length']==y['length']
    unchanged=lambda r:[n for n in r['notes'] if not t<=n[1]<u]
    assert unchanged(x)==unchanged(y)
    report['probes'].append(tags+[i,0,u-t,cfg['instrument']])
    print(name,case['index'],t,u,report['cases'][tags[1]]['attacks'])
assert report['probes']
path=ROOT/'local/round028/withdrawal'
target=path/('takes-'+player.name)
target.mkdir(parents=True,exist_ok=True)
dump=lambda data:json.dumps(data,indent=1,default=lambda a:a.item())+'\n'
(target/'source.json').write_text(dump(bank))
subprocess.run(['node',ROOT/'pretrain/round024/pack.mjs',path/player.name],check=True)
links=json.loads((target/'links.json').read_bytes())
assert set(links['takes'])==set(report['cases'])
report['fragments']=links['takes']
(HERE/'takes.json').write_text(dump(report))
lines=['# Local auditions of a withdrawn entry','',
       'Each comparison uses the captured performance in the ordinary local instrument. The second reading uses the experimental short exit. Editing either score returns to ordinary generation.','']
for a,b,i,*_ in report['probes']:
    r=report['cases'][a]
    url='http://127.0.0.1:8778/labs/continuonet/#'
    lines.append(f"* {a.split('-')[0].title()} panel, seed {r['seed']}, {r['start']:.2f}–{r['arrival']:.2f} s. "
                 f"[Ordinary]({url+links['takes'][a]}) · [Short exit]({url+links['takes'][b]})")
(HERE/'LISTEN.md').write_text('\n'.join(lines)+'\n')

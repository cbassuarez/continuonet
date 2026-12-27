"""Separate transfer, controls and the selected positive examples. No pooled denominator."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from statistics import median
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from runner import L,cases
from probe import requests
from auditions import original

def dump(name,obj):
    (D/name).write_text(json.dumps(obj,indent=1)+'\n')

def rows(name):
    return [json.loads(s) for s in (L/(name+'.jsonl')).read_text().splitlines()]

def panel():
    parent,whole,ctl=map(rows,['parent','full','controls'])
    assert len(whole)==len(ctl)==len(parent)==288
    for a,b,c,(i,config) in zip(parent,whole,ctl,cases(),strict=True):
        assert a['seed']==b['seed']==c['seed']==config['seed'] and i==a['line']==b['line']==c['line']
        assert a['sha']==c['reference'] and b['sha']==c['full']['sha'] and b['memory']==c['full']['report']
        assert a['approaches']==b['approaches'] and a['events']==b['events']
        assert all(t['sha']==a['sha'] or t['report']['status']=='accepted'
                   for t in c.values() if type(t)==dict)
    def summarize(mode,line=None):
        records=[r for r in ctl if line is None or r['line']==line]
        trials=[r[mode]['report'] or {} for r in records]
        offers=[x for v in trials for x in v.get('offers',[])]
        bylag=Counter(o['lag'] for o in offers)
        switches=sum(o['choice']!=o['baseline'] for o in offers)
        decisions=Counter(x.get('reason','retained') for v in trials for x in v.get('attempts',[]))
        changes=[dict(seed=r['seed'],event=r[mode]['report']['event'],midi=r[mode]['sha'],
                before=r[mode]['report']['before'],after=r[mode]['report']['after'],
                activity=r[mode]['report']['activity']) for r in records if r[mode]['sha']!=r['reference']]
        return dict(played=len(records),eligible=sum(bool(v.get('offers')) for v in trials),
            offers=len(offers),lag=bylag,different_winner=switches,replays=decisions,
            changed=len(changes),cases=changes)
    summary={m:summarize(m) for m in ('full','timing','recent','prior-muted','cue-muted')}
    log=dict(controls=summary,lines=[summarize('full',i) for i in range(6)],
        checks=dict(parent=len(parent),messages_matched=True,ordinary_repeated=len(whole),
              contacts=sum(row['notes'] for row in whole),events=sum(row['events'] for row in whole),
              approaches=sum(len(r['approaches']) for r in whole),
              previous_faults=sum(bool(f) for r in parent for f in r['approaches']),
              faults=sum(bool(f) for r in whole for f in r['approaches'])),
        midi={m:sha256(''.join(r[m]['sha'] for r in ctl).encode()).hexdigest() for m in summary})
    assert log['checks']['previous_faults']==log['checks']['faults']
    return log

def sample(name,start,size):
    data=rows(name)
    assert [r['seed'] for r in data]==list(range(start,start+size))
    relevant=[r for r in data if 'choices' in r]
    attempts=[r for r in relevant if len(set(r['choices']))>1]
    assert all('changed' in r for r in attempts)
    kept=[r for r in attempts if r['changed']]
    pitch=[r['seed'] for r in kept if set(r['played'][0][-1])!=set(r['played'][1][-1])]
    for r in attempts:
        assert all(report['reference']==r['base'][0] for report in r['reports'])
        assert set(r['controls'])=={'recent','timing','cue-muted','prior-muted'}
    return dict(seeds=[start,start+size-1],total=size,failed=sum('failure' in r for r in data),
                scored=len(relevant),switched=len(attempts),new_sequence=len(kept),new_pitch=pitch,
                attempts=[dict(seed=r['seed'],delta=r['delta'],choices=r['choices'],
                      status=[c['status'] for c in r['reports']],attempts=[c['attempts'] for c in r['reports']],
                      controls={m:t[0] for m,t in r['controls'].items()},played=r['played']) for r in attempts])

def selected(root):
    panel=json.loads((L/('probe-'+root.name+'.json')).read_text())
    result={}
    for name,a in panel.items():
        if not name.endswith('plain'):continue
        b=panel[name[:-5]+'stroke']
        assert a['source']!=b['source']
        assert a['bridges']==b['bridges'] and a['preceding'][:1]==b['preceding'][:1]
        assert a['preceding'][2:]==b['preceding'][2:] and a['preceding'][1][1:]==b['preceding'][1][1:]
        assert a['preceding'][1][0]!=b['preceding'][1][0]
        assert a['report']['reference']==b['report']['reference'] and a['controls']==b['controls']
        result[name[:-6]]=dict(controls=a['controls'],sequence=a['upper']!=b['upper'],
              pitch=set(a['upper'])!=set(b['upper']),played=[dict(upper=v['upper'],midi=v['midi'],
              delta=v['report']['offers'][0]['delta'],status=v['report']['status']) for v in (a,b)])
    return result

def legacy(root):
    from unittest.mock import patch
    from runner import init
    reader=init(root)
    from r042 import memory42 as mem
    out={}
    for mode in ('full','cue-muted','recent','timing','prior-muted','zero'):
        def score(xs,lag):return 0 if mode=='zero' else mem.net.score(xs,lag,mode)
        with patch.object(mem,'correction',score):
            p=reader.chains(**original())
            reader.verified42(p)
            tr=p['round024']
            m=tr['memory42']
            out[mode]=dict(event=m.get('event'),status=m['status'],midi=tr['sha256'],
                at11=next(o for o in m['offers'] if o['event']==11))
    return out
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    comparison=panel()
    for k,v in comparison['controls'].items():print(k,v['eligible'],v['offers'],v['different_winner'],v['changed'])
    dump('results.json',dict(complete=comparison,earlier=selected(root),primary=sample('sixteen',426000,512),
         additional=[sample('more0',426512,1024),sample('more1',427536,1024)],steps=legacy(root)))

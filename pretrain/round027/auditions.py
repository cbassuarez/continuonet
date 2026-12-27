"""Regenerate the original repertoire, then the matched recurring grips and physical returns."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round026 import auditions as prior
takes=prior.previous.takes


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def select(rows):
    for mode in ('cue-muted','prior-muted','recent'):
        for r in sorted(rows,key=lambda item:(item['cfg']['seed'],item['event'],item['lag'],item['case'],item['cfg']['instrument'])):
            a,b=r['trials'][mode],r['trials']['full']
            if (a['active']!=b['active'] and a['grips'] and b['grips']
                    and 'blocked' not in (a['status'],b['status'])):
                return r,mode


def extra(render,bank):
    results=prior.extra(render,bank)
    assert json.loads(json.dumps(bank))==read('../round026/takes')['cases'] and len(bank)==82
    follow=results['follow']=[]
    def pair(label,r,ctrl):
        j,lag=r['event'],r['lag']
        cfg=r['cfg']
        tags=[]
        for arm,mode in [('short',ctrl),('full','full')]:
            tag='history-'+label+'-'+arm
            tags.append(tag)
            p=render(tag,dict(cfg,repeat=dict(event=j,lag=lag,state=mode)))
            info=p['round024']['echo25']
            proof=info['comparison']
            assert proof['passed'] and proof['all_grips'] and proof['checks']['protected']
            assert bank[tag]['sha256']==r['trials'][mode]['midi']
            t=takes.reading(p)
            start,stop=t['bass'][j:j+2]
            import record
            time=record.clock(p)[1]
            attacks=sorted([round(1000*(time(n['on'])-start)),n['m']] for n in p['actions']
                if n['event']==j and n['hand']=='R')
            bank[tag].update(instrument=cfg['instrument'],event=j,lag=lag,mode=mode,start=start,
                             attacks=attacks,observed=info['rows'][0])
            if label in ('line','organ','new'):
                follow.append([tag,j])
        a,b=map(bank.get,tags)
        assert a['observed']['recent']==b['observed']['recent']
        assert a['attacks']!=b['attacks'] and a['start']==b['start']
        if ctrl=='cue-muted':
            assert a['observed']['target']==b['observed']['target']
            assert a['observed']['visible'] is None and b['observed']['visible']==0
        else:
            assert a['observed']['target']!=b['observed']['target']
        print(tags,start,a['attacks'],b['attacks'],flush=True)
        results['probes'].append([*tags,j,0,stop-start,cfg['instrument']])
    standard=read('standard')['comparisons']
    for name,seed in [('pulse',25124),('line',25137)]:
        example,=[r for r in standard if r['cfg']['seed']==seed]
        pair(name,example,'prior-muted')
    fresh=read('fresh')['comparisons']
    second,=[r for r in fresh if r['case']=='triple' and r['cfg']['instrument']=='organ'
             and r['cfg']['seed']==27003 and r['event']==20 and r['lag']==8]
    pair('organ',second,'prior-muted')
    choice=select(fresh)
    if choice and choice[0]['source']!=second['source']:
        pair('new',*choice)
    for d,label in [(8,'eight'),(16,'sixteen')]:
        single,=[r for r in fresh if r['case']=='compound' and r['cfg']['instrument']=='harpsichord'
                 and r['cfg']['seed']==27005 and r['event']==20 and r['lag']==d]
        pair(label,single,'cue-muted')
    for row in read('paths')['moves']:
        if row['group']!='fresh':
            continue
        cfg=row['cfg']
        event=row['detail']['event']
        tags=[]
        for arm in ('plain','breath'):
            tag='history-'+row['name'].replace('_','-')+'-'+arm
            tags.append(tag)
            p=render(tag,dict(cfg,breath=arm=='breath'))
            start=takes.reading(p)['bass'][event]
            bank[tag].update(instrument=cfg['instrument'],event=event,start=start)
            assert bank[tag]['sha256']==(row['sha256'] if arm=='breath' else row['detail']['source'])
            if row['name']=='late_bass':
                follow.append([tag,event])
        results['probes'].append([*tags,event,0,.46,cfg['instrument']])
    results['workerCount']=26+len(bank)-82
    return results


if __name__=='__main__':
    takes.main(Path(sys.argv[1]).resolve(),report=HERE,extra=extra)

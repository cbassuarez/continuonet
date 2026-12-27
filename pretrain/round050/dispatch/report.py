"""Preserve request, effect on score and physical execution separately."""
from pathlib import Path
import sys,json,csv
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import ARCHIVE,PRIOR,NEW,CONTROL,OUT,HERE,filehash,sha,run
from compare import facts
from capture import fp


def delta(x,y):
    fields=['midi','notes','rows','registration','tempo','seed','lines','structure','sites','by_join','judge']
    def select(rows):return sorted((v['track'],v['pitch'],v['end'],v['finger']) for v in rows)
    changes={k:x[k]!=y[k] for k in fields}
    changes['keys_releases_fingers']=select(x['rows'])!=select(y['rows'])
    for k in ('first','second','finish','left','ornament_sites'):
        changes[k]=x['profile'][k]!=y['profile'][k]
    return [k for k in changes if changes[k]]


def schedule(p):return {k:v for k,v in p['render'].items() if k!='join29'}


def main():
    raw=(OUT/'records.json').read_bytes()
    body=json.loads(raw)
    assert body['player']==ARCHIVE and body['adapter']==NEW and body['bridge']==CONTROL and body['baseline']==PRIOR
    assert body['driver']==filehash(HERE/'replay.py')
    baseline=(run.OUT/'records.json').read_bytes()
    assert sha(baseline)==PRIOR
    old=json.loads(baseline)['rows']
    rows=body['rows']
    assert len(rows)==128
    report=dict(archive=ARCHIVE,capture=sha(raw),baseline=PRIOR,adapter=NEW,bridge=CONTROL,
        run=body['driver'],measure=filehash(Path(__file__)),by_label={},counts=Counter(),
        vs_direct=Counter(),vs_unlabelled=Counter(),vs_empty=Counter(),pair_changes=Counter(),changes=[])
    t=report['counts']
    details=[]
    for i,(r,control) in enumerate(zip(rows[:64],rows[64:],strict=True)):
        j,k=divmod(i,2)
        group=old[4*j]
        assert i==r['index']==control['index'] and group['id']==r['line']==control['line']
        assert r['variant']=='opening' and control['variant']=='empty'
        tag=r['label']
        assert tag==group['genres'][k]
        direct=old[4*j+1]['results'][k]
        unlabeled=group['results'][k]
        x=r['value']
        y=control['value']
        assert all(q['status']=='played' for q in (x,y,direct,unlabeled))
        assert r['cfg']==dict(unlabeled['wire'],style=tag)==x['wire']
        assert y['wire']==dict(x['wire'],continuation=dict(keep=None))
        assert x['calls'][-1]['kw']==dict(unlabeled['calls'][-1]['kw'],style=tag)
        assert y['calls'][-1]['kw']==dict(x['calls'][-1]['kw'],continuation=dict(keep=None))
        assert x['style']==x['prior']==tag==y['style']==y['prior']
        assert x['pulse'] is y['pulse'] is None and 'upper' not in x['wire']
        assert x['prior_labels']==x['applied']==y['prior_labels']==y['applied'] and set(x['applied'])=={tag}
        assert 'join29' not in x['render']
        hand=y['render']['join29']
        assert hand['before'] is None and hand['keep'] is None and hand['after']['body']['closed']
        assert hand['after']['body']['stages']==1 and hand['edits']==hand['pause_ms']==0
        for record in (direct,unlabeled,x,y):
            record['profile'],record['measured']=facts(group,record)
        t.update(inputs=1,accepted=x['judge']=='accepted',retries=len(x['calls'])-1,empty_retries=len(y['calls'])-1,
            empty_accepted=y['judge']=='accepted',same_schedule_old=schedule(x)==schedule(unlabeled),
            same_schedule_empty=schedule(x)==schedule(y),literal=x['measured']['complete'],
            held=x['measured']['held'],opportunities=x['measured']['due'],support80=x['measured']['support80'])
        attr=report['by_label'].setdefault(tag,dict(weights=x['weights'],jobs=0,candidates=0,sites=0,nonzero=0))
        attr['jobs']+=1
        attr['candidates']+=x['applied'][tag]
        attr['sites']+=len(x['placement_slots'])
        attr['nonzero']+=x['nonzero']
        for label,other in [('vs_direct',direct),('vs_unlabelled',unlabeled),('vs_empty',y)]:
            report[label].update(delta(x,other))
        if k==1:
            first=rows[i-1]['value']
            report['pair_changes'].update(delta(x,first))
            t.update(pairs=1,pair_same_schedule=schedule(x)==schedule(first))
        if x['midi']!=unlabeled['midi']:
            before=schedule(unlabeled)
            after=schedule(x)
            assert [q[0] for q in before['notes']]==[q[0] for q in after['notes']]
            report['changes'].append(dict(index=i,style=tag,seed=x['seed'],line=r['line'],meter=group['meter'],
                previous=[q for q in unlabeled['sites'] if q not in x['sites']],
                current=[q for q in x['sites'] if q not in unlabeled['sites']],
                tempo_before=[q for q in unlabeled['tempo'] if q not in x['tempo']],
                tempo_after=[q for q in x['tempo'] if q not in unlabeled['tempo']],
                max_onset_delta_ms=round(1000*max(abs(a[1]-b[1]) for a,b in zip(before['notes'],after['notes'],strict=True)),6),
                length_delta_ms=round(1000*(after['length']-before['length']),6)))
        details.append([i,r['line'],group['meter'],group['instrument'],tag,x['seed'],x['style'],x['prior'],direct['prior'],
            x['applied'][tag],x['nonzero'],len(x['placement_slots']),x['judge'],x['midi'],direct['midi'],unlabeled['midi'],y['midi'],
            fp(x['rows']),fp(x['tempo']),fp(schedule(x)),hand['after']['digest']])
    with (HERE/'cases.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('index line meter instrument request seed style prior direct_prior candidates nonzero slots judge current_midi direct_midi old_bridge_midi empty_midi assignments tempo schedule empty_history'.split())
        writer.writerows(details)
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')
    print({k:v for k,v in report.items() if k not in ('changes','archive','adapter','capture','baseline','bridge','run','measure')})


if __name__=='__main__':main()

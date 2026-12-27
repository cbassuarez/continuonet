"""Verify the exact bridge responses against R053 and the corresponding R054 native projection."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from check import baseline,write,audit,OUT,CANDIDATE,SHA,PRIOR

def run(script,cases,palette,prior,reference,direct):
    rows=[]
    for i,(group,label,cfg,exp) in enumerate(audit.bridge_cases(cases,palette)):
        audit.trim()
        issues=[]
        info=dict(i=i,group=group,label=label,seed=exp['seed'],prior=reference[i],issues=issues)
        rows.append(info)
        def test(ok,msg):
            if not ok:issues.append(msg)
        try:
            assert cfg['seed']==exp['seed'] and cfg['tries']==1
            flags=script['readable'](cfg['text']+' '+(cfg.get('finish') or ''),cfg['key'])
            test(all(flags) and flags==exp.get('flags',flags),'readability')
            ans=json.loads(script['realize'](json.dumps(cfg)))
            info['response']=audit.digest(ans)
            if 'error' in ans:raise AssertionError(ans['error'])
            test(ans['seed']==exp['seed'],'wrong seed')
            test(all(len(r)==4 and r[2]>r[1] for r in ans['notes']),'note duration')
            old_midi=exp.get('midi',exp.get('sha256'))
            changed=info['response']!=reference[i]
            info.update(changed=changed,sha256=ans['sha256'],midi_changed=ans['sha256']!=old_midi)
            if group=='requests':
                src=direct[i]
                test(src['seed']==ans['seed'] and src['sha256']==ans['sha256'],'native MIDI')
                test(src['projection']==info['response'],'native full projection')
                test(len(ans['bass'])==exp['events'],'bass count')
                test(changed==src['changed'],'divergent delivery')
            else:
                test(not changed and ans['sha256']==exp['midi'],'palette')
                test(audit.digest(ans['notes'])==exp['schedule'],'palette schedule')
        except Exception as e:
            issues.append(repr(e)[:260])
        if info.get('changed') or issues and i<10:
            print('bridge',i,label,issues,flush=True)
        if (i+1)%50==0:print('bridge',i+1,sum(bool(r['issues']) for r in rows),'issues',flush=True)
    bad=dict(palette[0]['config'],text='C3*1 G2:22*2 C3:53*1')
    flags=script['readable'](bad['text'],bad['key'])
    invalid=json.loads(script['realize'](json.dumps(bad)))
    assert flags==[True,False,True] and invalid==prior['bridge']['invalid']
    return rows,invalid

def main():
    prior,cases,palette=baseline()
    direct=json.loads((OUT/'direct.json').read_bytes())
    assert len(direct)==185
    reference=json.loads((OUT/'responses53.json').read_bytes())
    assert audit.digest(reference)==prior['bridge']['ordered_digest']
    assert audit.hash_bytes(CANDIDATE.with_suffix('.zip').read_bytes())==SHA
    package=audit.player(CANDIDATE,54)
    script={}
    exec(compile(audit.source('bridge'),'bridge.py','exec'),script)
    assert script['reader'] is audit.reader
    bridge,invalid=run(script,cases,palette,prior,reference,direct)
    write(OUT/'bridge.json',bridge)
    assert len(bridge)==220
    ordered=[('requests' if r['i']<175 else 'repertoire',r['seed'],r.get('sha256'),r.get('ledger')) for r in direct]
    failures=[dict(source=n,i=r['i'],name=r['label'],issues=r['issues']) for n,rs in [('native',direct),('bridge',bridge)]
              for r in rs if r['issues']]
    changes=[]
    for row in direct:
        if not row.get('changed'):continue
        i=row['i']
        delta=dict(row)
        del delta['issues']
        if i<175:
            delta['response_before']=bridge[i]['prior']
            delta['response_after']=bridge[i].get('response')
        changes.append(delta)
    output=dict(player=package,reference=prior['player'],prior_proof=audit.hash_bytes(PRIOR.read_bytes()),
        pins={k:v for k,(_,v) in audit.FILES.items()},
        direct=dict(n=len(direct),issues=sum(bool(r['issues']) for r in direct),
            before=prior['direct']['ordered_digest'],after=audit.digest(ordered),
            emitted=sum('sha256' in r for r in direct),
            contacts=sum(r.get('contacts',0) for r in direct),
            status=Counter(r.get('intent','failure') for r in direct),
            changed_midi=len(changes),changed_ledger=sum(r.get('ledger_changed',False) for r in direct),
            causes=Counter(k for r in changes for k in r['causes']),
            changed_clock=sum(r['changed_clock'] for r in changes),changed_left=sum(r['changed_left'] for r in changes)),
        bridge=dict(n=len(bridge),before=prior['bridge']['ordered_digest'],
            after=audit.digest([r.get('response') for r in bridge]),groups=Counter(r['group'] for r in bridge),
            issues=sum(bool(r['issues']) for r in bridge),invalid=invalid,
            changed_indices=[r['i'] for r in bridge if r.get('changed')]),
        changes=changes,failures=failures,passed=not failures)
    write(D/'results.json',output)
    print(output['direct'],output['bridge'],failures[:4],flush=True)
    assert output['passed']

if __name__=='__main__':main()

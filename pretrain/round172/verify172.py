"""Reconcile the sealed local audition. Report inherited failures even on a reproducible run."""
import sys,json
from collections import Counter
from hashlib import sha256
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v)) for v in ('119','104','095')]
from verify119 import read,rebuild,sequence,SOURCE

def native():
    m,acc,reg,ctl,holds,returns,sec=[read(k,D) for k in
        ('candidate','accepted','regression','controls','suspensions','returns','sections')]
    rebuild('172')
    assert m['parent']==read('candidate',P/'round167')['after_sha256']
    assert m['after_sha256']==acc['archive']==reg['archive']
    assert (acc['native'],acc['bridge'],acc['contacts'])==(185,220,14473)
    assert len(reg['jobs'])==reg['summary']['calls']==400 and reg['summary']['bad']==1
    exceptions=[(i,j['case'],j['bad']) for i,j in enumerate(reg['jobs']) if j['bad']]
    assert exceptions==[(273,'stress-164',['direction'])]
    # Preserve the actual failed comparison. Check its scope on both endpoints.
    def ledger(v):
        return json.loads((L.parent/('round'+v)/'regression.jsonl').read_bytes().splitlines()[273])
    old,former,now=map(ledger,('075','165','172'))
    assert old['marks']==former['marks']==[[2,3,'cantizans',2,70,71]]
    assert now['marks']==[[2,3,'tenorizans',2,73,71]]
    assert now['midi']==reg['jobs'][273]['midi']
    assert old['bass']==former['bass']==now['bass']
    for x in (old,former,now):
        assert x['holds']==[6] and x['b']==54 and x['grip']==[66,70,73] and not x['bad']
    def close(x):
        return sorted((a['i'],a['hand'],a['m']) for a in x['acts'] if a['i']>=6)
    assert close(now)==close(old)==close(former)
    assert ctl['checkpoint']==sec['checkpoint']==returns['checkpoint']==m['checkpoint']
    assert set(ctl['changes'])=={'Am7-sicilienne-'+k for k in ('zero','light','fixed','meter')}
    assert sum(t['calls'] for t in sec['sections'].values())==364
    assert sum(t['n'] for t in sec['divisions'].values())==274
    assert not sum(t['failed'] for t in sec['divisions'].values())
    assert returns['total']['stages']==116
    for k,counts in [('fixed',(12,2,9,1,44)),('new',(36,10,23,3,45))]:
        h=holds[k]
        assert h['archive']==m['after_sha256']
        assert tuple(h['totals'][n] for n in ('requests','preserved','recovered','refused','holds'))==counts
    return dict(archive=m['after_sha256'],accepted=acc,regression=reg['summary'],
        failedDirection=dict(case=exceptions[0][1],earlier=old['marks'],later=now['marks'],
                             finalGrip=now['grip'],finalBass=now['b'],hold=now['holds']),
        changedControls=sorted(ctl['changes']),suspensions={k:h['totals']for k,h in holds.items()},
        streams=returns['total'])

def browser():
    m,routes,takes,before,sound,fresh,replay=[read(k,D)for k in
        ('candidate','routes','takes','before','sound','fresh','replay')]
    info=routes['info']
    assert info['entry']=='reader.chains' and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    prev=read('routes',P/'round165')
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit'):
        assert info[k]==prev['info'][k]
    assert routes['count']==prev['count']+8==615
    assert all(x['checkpoint']==m['checkpoint'] for x in (info,takes,replay,fresh,sound))
    assert before['checkpoint']==read('candidate',P/'round167')['checkpoint']
    assert before['declined']==['source-r172-held'] and not takes['declined']
    assert all(x['session']==info['session'] for x in (fresh,sound,replay))
    assert not fresh['errors'] and len(replay['cases'])==len(fresh['observed'])==len(takes['cases'])==8
    for k,v in sound['files'].items():
        assert sha256((L/(k+'.wav')).read_bytes()).hexdigest()==v['sha256']
    counts=Counter(routes=routes['count'])
    for key,t in takes['cases'].items():
        label=t['label']
        h=fresh['observed'][label]
        r=replay['cases'][key]
        w,=[row for row in sound['windows'] if row['label']==label]
        assert h['identical'] and h['fixed'] and h['hit']['midi']==t['sha256']
        assert h['maxSeconds']<1e-8 and t['contacts']==h['hit']['notes']==r['contacts']
        assert t['events']==r['bass'] and r['maxMs']<=2.500001
        assert t['witness']
        for a,b in zip(t['witness'],h['struck'],strict=True):
            assert max(abs(u-v) for u,v in zip(a,b,strict=True))<1e-8
        if label!='held':
            a=before['cases'][key]
            assert (a['sha256']==t['sha256'])==(label=='sixth')
            if label!='fifth':assert w['bassUnchanged'] and t['contacts']==a['contacts']
            if label=='sixth':assert w['mix']['rms']<.00001
            else:assert w['mix']['rms']>.001 and w['mix']['relative']>.01
        counts.update(cases=1,contacts=t['contacts'],witness=len(t['witness']))
    assert counts['contacts']==417
    return dict(counts,maxReplayMs=max(r['maxMs'] for r in replay['cases'].values()),
                session=info['session'])

if __name__=='__main__':
    evidence=native()
    if '--native' not in sys.argv:
        evidence['browser']=browser()
        path=D/'proof.json'
        if '--write' in sys.argv:path.write_text(json.dumps(evidence,indent=1,sort_keys=True)+'\n')
        assert json.loads(path.read_bytes())==evidence
    print('Reproduced the evidence, including the unresolved direction change and four control changes.')
    print(evidence.get('browser'))

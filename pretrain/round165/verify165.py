"""Physical, section, timbral and matched-site evidence for the same archive."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,subprocess,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v))for v in ('165','163','159','158','155','153','152','148','143','139','125','119','104')]
from verify125 import ordinary,read,folder,matches
from verify119 import sequence,SOURCE
from verify158 import check
import other165

def browser():
    old=folder('161')
    m,routes,takes,before,sound,fresh,replay=[read(s,D)for s in
        ('candidate','routes','takes','before','sound','fresh','replay')]
    info=routes['info']
    assert info['entry']=='reader.chains'and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[k]==read('routes',old)['info'][k]
    assert routes['count']==read('routes',old)['count']+6==607
    assert all(x['checkpoint']==m['checkpoint']for x in (info,takes,replay,fresh,sound))
    assert before['checkpoint']==read('candidate',old)['checkpoint']
    assert all(x['session']==info['session']for x in (fresh,sound,replay))
    assert not fresh['errors']and len(replay['cases'])==len(fresh['observed'])==len(takes['cases'])==6
    for k,v in sound['files'].items():
        assert sha256((L/(k+'.wav')).read_bytes()).hexdigest()==v['sha256']
    totals=Counter(routes=routes['count'])
    for key,t in takes['cases'].items():
        a=before['cases'][key]
        w,=[z for z in sound['windows']if z['label']==t['label']]
        h=fresh['observed'][t['label']]
        r=replay['cases'][key]
        for name in ('name','slot','events','seconds','contacts','seed','lower','ending','clock',
                     'instrument','ordinary','shape','start','stop'):
            assert t[name]==a[name],(name,key)
        control=t['label']=='hold'
        assert (t['sha256']==a['sha256'])==control
        assert h['identical']and h['fixed']and h['hit']['midi']==t['sha256'] and h['maxSeconds']<1e-8
        count=len(t['witness'])
        assert t['contacts']==h['hit']['notes']==r['contacts']==a['contacts']
        assert t['events']==r['bass']and r['maxMs']<=2.501
        assert w['previous']['rms']<1e-5
        for x,z in zip(t['witness'],h['struck'],strict=True):
            assert max(abs(i-j)for i,j in zip(x,z,strict=True))<1e-8
        assert [r for z in w['changed']for r in z['early']]==a['witness']
        assert [r for z in w['changed']for r in z['now']]==t['witness']
        for z,b in zip(w['changed'],t['windows'],strict=True):
            assert all(z[k]==x for k,x in b.items())
            mix=z['mix']
            if control:assert mix['rms']<1e-5
            else:
                assert mix['rms']>.001 and mix['relative']>.01
                assert z['start']-.005<=mix['first']<=z['stop']
            totals[z['form']]+=1
        totals.update(cases=1,contacts=t['contacts'],witness=count)
    assert totals['contacts']==1350 and totals['witness']==63
    return totals

def main():
    ordinary(folder('164'),folder('161'))
    t=check('165','164')
    differences=matches('161','165')
    assert all(differences[k]==0 for k in ('wanted','played','sounded'))
    assert differences['midi']==6
    for name in ('history','returns','sections','controls','retry','hands'):
        def comparable(d):
            return {k:v for k,v in read(name,d).items()if k not in ('archive','version','checkpoint')}
        assert comparable(D)==comparable(folder('161')),name
    jobs=Counter(name.split('-')[0]for name,c,x,y in other165.cases())
    assert jobs==dict(arrival=1,style=8,section=6)
    for script in ('measure165','proof165'):
        subprocess.run([sys.executable,'-IB',D/(script+'.py')],check=True)
    reports=read('measurements',D)
    assert reports['previous']['summary']['requests']==sum(jobs.values())
    assert reports['trial']['summary']['laterInvitations']==2
    for name in ('first','balanced','natural','controls'):
        assert not reports[name]['summary']['laterInvitations']
    summary=dict(checked=t,browser=browser(),sections=differences,
         otherChanges=jobs,negative=read('corruptions',D),
         paired={k:z['summary']for k,z in reports.items()})
    path=D/'proof.json'
    if '--write'in sys.argv:path.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==summary
    print(summary['browser'],jobs,flush=True)

if __name__=='__main__':main()

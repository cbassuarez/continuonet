"""Reconcile the joined releases, hand invariants, room responses and exact Play requests."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,subprocess,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v))for v in ('161','160','159','158','155','153','152','148','143','139','125','119','104')]
from verify125 import ordinary,read,folder,matches
from verify119 import sequence,SOURCE
from verify158 import retained,style,check
from compare160 import reconcile
import room160,transfer161

def browser():
    old=folder('158')
    m,routes,takes,before,sound,fresh,replay=[read(s,D)for s in
        ('candidate','routes','takes','before','sound','fresh','replay')]
    info=routes['info']
    assert info['entry']=='reader.chains'and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[k]==read('routes',old)['info'][k]
    assert routes['count']==read('routes',old)['count']+7==601
    assert all(x['checkpoint']==m['checkpoint']for x in (info,takes,replay,fresh,sound))
    assert before['checkpoint']==read('candidate',old)['checkpoint']
    assert all(x['session']==info['session']for x in (fresh,sound,replay))
    assert not fresh['errors']and len(replay['cases'])==len(fresh['observed'])==len(takes['cases'])==7
    for k,v in sound['files'].items():
        assert sha256((L/(k+'.wav')).read_bytes()).hexdigest()==v['sha256']
    totals=Counter(routes=routes['count'])
    for key,t in takes['cases'].items():
        a=before['cases'][key]
        w,=[z for z in sound['windows']if z['label']==t['label']]
        h=fresh['observed'][t['label']]
        r=replay['cases'][key]
        for name in ('name','slot','events','seconds','contacts','seed','lower','ending','clock','actions',
                     'instrument','ordinary','shape','start','stop'):
            assert t[name]==a[name],(name,key)
        control=t['label']=='wave'
        assert (t['sha256']==a['sha256'])==control
        assert h['identical']and h['fixed']and h['hit']['midi']==t['sha256'] and h['maxSeconds']<1e-8
        count=len(t['witness'])
        assert t['contacts']==h['hit']['notes']==r['contacts']==a['contacts']
        for x,y,z in zip(t['witness'],a['witness'],h['struck'],strict=True):
            assert x[:2]==y[:2]and x[3:]==y[3:]and (x[2]==y[2]if control else x[2]>y[2])
            assert max(abs(i-j)for i,j in zip(x,z,strict=True))<1e-8
        assert t['events']==r['bass']and r['maxMs']<=2.501
        assert t['focus']==[x for x in t['witness']if t['start']<=x[1]<t['stop']]
        if control:
            assert count==9 and w['selected']==w['changed']==0
            assert w['focus']['rms']<1e-5 and w['mix']['rms']<1e-5
        else:
            assert w['selected']==len(t['focus'])and w['changed']==count
            for field in ('mix','focus'):
                z=w[field]
                assert z['rms']>.001 and z['relative']>.01
                assert w['start']<=z['first']<w['stop']
            assert min(x[2]for x in a['focus'])-.003<=w['focus']['first']<=min(x[2]for x in t['focus'])+.03
        totals.update(cases=1,contacts=t['contacts'],changed=0 if control else count,
                      brush=count if control else 0,focused=w['selected'])
    assert totals['contacts']==1642 and totals['changed']==45
    return totals

def lengths():
    from cross95 import read as cross
    a,b=map(cross,('158','161'))
    changed=style('158','161')
    notes={}
    for uid in changed:
        cnt=0
        for x,y in zip(a[uid]['hands'],b[uid]['hands'],strict=True):
            if x==y:continue
            assert x['track']==2 and x['end']<y['end'] and dict(x,end=y['end'])==y
            cnt+=1
        for x,y in zip(a[uid]['segments'],b[uid]['segments'],strict=True):
            if x==y:continue
            assert dict(x,contacts=y['contacts'])==y
            for u,v in zip(x['contacts'],y['contacts'],strict=True):
                assert u[:1]==v[:1]and u[2:]==v[2:]and u[1]<=v[1]
        notes[uid]=cnt
    return notes

def main():
    def clean(z):return json.loads(json.dumps(z))
    ordinary(folder('160'),folder('158'))
    check('161','160')
    for v in ('160','161'):
        assert clean(reconcile(v))==read('exposure',folder(v))
    differences=matches('158','161')
    assert all(differences[k]==0 for k in ('wanted','played','sounded'))
    for name in ('history','returns','sections','controls','retry'):
        def comparable(d):
            return {k:v for k,v in read(name,d).items()if k not in ('archive','version','checkpoint')}
        assert comparable(D)==comparable(folder('158')),name
    result,rows=transfer161.compare()
    assert clean(result)==read('exposure-others',D)and clean(rows)==room160.packet('161','other')['rows']
    room160.analyze('160')
    room160.analyze('161',['160'])
    subprocess.run([sys.executable,'-IB',D/'proof161.py'],check=True)
    summary=dict(arrivals=retained('158','161'),browser=browser(),styles=lengths(),
                 sections=differences,negative=read('corruptions',D))
    print(summary,flush=True)
    room160.analyze('161',arm='other')
    path=D/'proof.json'
    if '--write'in sys.argv:path.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==summary

if __name__=='__main__':main()

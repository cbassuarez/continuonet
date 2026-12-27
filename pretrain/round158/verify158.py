"""Reconcile the four sealed readers, resulting hands, transfers and listening files."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,subprocess,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v))for v in ('158','155','153','152','148','143','139','125','119','104')]
from verify125 import ordinary,read,folder,matches
from verify119 import sequence,SOURCE
from compare155 import compare
import transfer158,inside158

def browser():
    old=folder('152')
    m,routes,takes,before,sound,fresh,replay=[read(s,D)for s in
        ('candidate','routes','takes','before','sound','fresh','replay')]
    info=routes['info']
    assert info['entry']=='reader.chains'and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[k]==read('routes',old)['info'][k]
    assert routes['count']==read('routes',old)['count']+8==594
    assert all(x['checkpoint']==m['checkpoint']for x in (info,takes,replay,fresh,sound))
    assert before['checkpoint']==read('candidate',old)['checkpoint']
    assert all(x['session']==info['session']for x in (fresh,sound,replay))
    assert not fresh['errors']and len(replay['cases'])==len(fresh['observed'])==len(takes['cases'])==8
    for k,v in sound['files'].items():
        assert sha256((L/(k+'.wav')).read_bytes()).hexdigest()==v['sha256']
    totals=Counter(routes=routes['count'])
    for key,t in takes['cases'].items():
        a=before['cases'][key]
        w,=[z for z in sound['windows']if z['label']==t['label']]
        h=fresh['observed'][t['label']]
        r=replay['cases'][key]
        for name in ('lower','clock','onset','start','stop','hand','heard','focus','ending','contacts','section'):
            assert t[name]==a[name]
        control=t['label']=='wave'
        assert (t['sha256']==a['sha256'])==control
        assert h['identical']and h['hit']['midi']==t['sha256'] and h['maxSeconds']<1e-8
        count=len(t['witness'])
        assert t['contacts']==h['hit']['notes']==r['contacts']==a['contacts']
        assert len(h['struck'])==count==len(a['witness'])
        assert all(x[1]==y[1]and (x[0]==y[0])==control
                   for x,y in zip(t['witness'],a['witness'],strict=True))
        assert t['events']==r['bass']and r['maxMs']<=2.501
        assert all(z['rms']>.001 for z in w['removed'])
        if control:
            assert t['witness']==a['witness']and count==9 and w['change']['rms']<1e-5
            assert len(w['repeat'])==3 and all(z['peak']<=1 and z['rms']<1e-5 for z in w['repeat'])
        else:assert w['change']['rms']>.01
        totals.update(cases=1,contacts=t['contacts'],changed=0 if control else count,
                      brush=count if control else 0,focused=t['heard'])
    assert totals['contacts']==2315 and totals['changed']==353
    return totals

def retained(a,b):
    from retained143 import read as reads
    report={}
    for tag in ('transfer','later','further','guard','unseen'):
        x,y=reads(a,tag),reads(b,tag)
        assert x.keys()==y.keys()
        changed=0
        for k,t in x.items():
            u=y[k]
            assert t.keys()==u.keys()
            if t!=u:
                assert {s for s in t if t[s]!=u[s]}=={'keys','midi','prefix'}
                changed+=1
        report[tag]=dict(n=len(x),prefix=changed)
    return report

def style(a,b):
    from cross95 import read as cross
    old,new=cross(a),cross(b)
    assert len(old)==576 and old.keys()==new.keys()
    changed=[]
    for l,x in old.items():
        y=new[l]
        if x==y:continue
        assert {k for k in x if x[k]!=y[k]}=={'hands','midi','segments'}
        def notes(z):
            ticks=sorted((h['tick'],h['track'])for h in z['hands'])
            lower=sorted((h['tick'],h['pitch'],h['end'],h['track'])for h in z['hands']if h['track']!=2)
            return ticks,lower
        assert notes(x)==notes(y)
        changed.append(l)
    return changed

def check(v,prior):
    # R125 required exact MIDI against R119. Here two forms contain a
    # deliberately varied roll. Independently prove the unchanged fields.
    from verify125 import play,streams,compare,summarize,study,inspect,exposure
    from compare119 import read as get
    from hands120 import read as hands

    d=folder(v)
    manifest=ordinary(d,folder(prior))
    data=play(v)
    assert read('sections',d)==data
    totals=Counter()
    for row in data['sections'].values():
        totals.update(row)
    assert totals['calls']==364 and not totals['failed']
    assert sum(row['n']for row in data['divisions'].values())==274
    assert all(not row['failed']for row in data['divisions'].values())
    assert read('controls',d)==compare(v)
    assert read('hands',d)==summarize('119',v)
    old,new=get('119','native'),get(v,'native')
    assert old.keys()==new.keys() and len(new)==120
    changes={k for k in old if old[k]!=new[k]}
    assert changes=={'F1-air','F1-sicilienne'}
    for k in changes:
        assert {s for s in old[k]if old[k][s]!=new[k][s]}=={'midi'}
    a,b=hands('152'),hands(v)
    assert a.keys()==b.keys() and len(b)==158
    assert {k for k in a if a[k]!=b[k]}==changes
    for k in changes:
        assert {s for s in a[k]if a[k][s]!=b[k][s]}=={'midi','slots'}
    if (d/'styles.json').exists():
        assert read('styles',d)==inspect(v)
        assert read('responses',d)==study(v)
    if v!='122':
        r=read('history',d)
        assert r['archive']==manifest['after_sha256']and r['unchanged']==16 and r['rejects']==4
    if (d/'returns.json').exists():
        assert read('returns',d)==json.loads(json.dumps(streams(v)))
    if (d/'retry.json').exists():
        subprocess.run([sys.executable,'-IB',P/'round123/retry123.py',v,'--check'],check=True)
    a=exposure(v)
    print(v,dict(totals),'acoustic test',a['rows'],a['contacts'],a['same'],flush=True)
    return totals

def main():
    def clean(z):return json.loads(json.dumps(z))
    for v in ('155','156','157','158'):
        parent='152'if v=='155'else str(int(v)-1)
        if v!='158':ordinary(folder(v),folder(parent))
        else:check(v,parent)
        assert clean(compare(v))==read('paired155',folder(v)),v
    differences=matches('152','158')
    assert all(differences[k]==0 for k in ('wanted','played','sounded'))
    for name in ('history','returns','sections','controls','retry'):
        def comparable(d):
            return {k:v for k,v in read(name,d).items()if k not in ('archive','version','checkpoint')}
        assert comparable(D)==comparable(folder('152')),name
    assert clean(transfer158.score())==read('transfer',D)
    assert clean(inside158.compare())==read('inside',D)
    subprocess.run([sys.executable,'-IB',D/'prove158.py'],check=True)
    summary=dict(arrivals=retained('152','158'),browser=browser(),styles=style('152','158'),
                 sections=differences,negative=read('negative',D))
    path=D/'proof.json'
    print(summary,flush=True)
    if '--write'in sys.argv:path.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==summary

if __name__=='__main__':main()

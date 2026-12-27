"""Test the rehearsal and both sounding hands against matching pinned readers."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+v))for v in ('152','148','143','139','125','119','104')]
from verify125 import ordinary,read,check,folder,matches
from verify119 import sequence,SOURCE
from compare152 import result

def browser():
    old=folder('148')
    m,routes,takes,before,sound,fresh,replay=[read(s,D)for s in
        ('candidate','routes','takes','before','sound','fresh','replay')]
    info=routes['info']
    assert info['entry']=='reader.chains'and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[k]==read('routes',old)['info'][k]
    assert routes['count']==read('routes',old)['count']+6
    assert all(x['checkpoint']==m['checkpoint']for x in (info,takes,replay,fresh,sound))
    assert before['checkpoint']==read('candidate',folder('151'))['checkpoint']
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
        for name in ('lower','clock','bound','depart','arrival','stop','end','cancel'):
            assert t[name]==a[name]
        assert t['sha256']!=a['sha256']
        assert h['identical']and h['hit']['midi']==t['sha256'] and h['maxSeconds']<1e-8
        count=len(t['witness'])
        assert t['contacts']==h['hit']['notes']==r['contacts']==a['contacts']+count
        assert len(h['struck'])==count==len(t['right'])-len(a['right'])
        assert not a['witness']and t['events']==r['bass']and r['maxMs']<=2.501
        assert w['earlier']['rms']<1e-5 and w['change']['rms']>.001
        x,y=w['levels']
        assert y['p10']>x['p10']and y['under50ms']<x['under50ms']
        if t['label'].startswith('answer'):
            assert t['bound']and all(n[0]!=t['bound'][2]for n in t['witness'])
            assert t['held']['tick']==a['held']['tick']and t['held']['end']<a['held']['end']
        totals.update(cases=1,contacts=t['contacts'],lifted=count,
                      belowBeforeMs=x['under50ms'],belowAfterMs=y['under50ms'])
    return totals

def main():
    for v in ('149','150','151','152'):
        parent=str(int(v)-1)
        if v!='152':ordinary(folder(v),folder(parent))
        else:check(v,parent)
    assert not any(matches('148','152').values())
    # The compressed packet hash includes the candidate pin. Verify both
    # artifacts first, then require identical designs and 576 actual rows.
    from cross95 import read as cross
    from compare97 import inspect
    assert read('styles',folder('148'))==inspect('148')
    assert cross('148')==cross('152')and len(cross('152'))==576
    for name in ['hands','history','returns','sections','controls','styles','responses','retry']:
        def comparable(d):
            items=read(name,d)
            if name=='styles':items.pop('inputs')
            return {k:v for k,v in items.items()if k not in ('archive','version','checkpoint')}
        assert comparable(D)==comparable(folder('148')),name
    summary=dict(panels=result(),browser=browser())
    p=D/'proof.json'
    print(summary['browser'],flush=True)
    if '--write'in sys.argv:p.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    assert json.loads(p.read_bytes())==summary

if __name__=='__main__':main()

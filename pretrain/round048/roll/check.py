"""Inspect output-level timing, cold history, calibration and player exclusions."""
from pathlib import Path
import itertools,json,sys,statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from learn import D,save,sha,prepare,fit,distributions,events,ARMS,law

def main():
    doc=json.loads((D/'results.json').read_bytes())
    assert all(sha(D/k)==v for k,v in doc['script'].items())
    data=prepare(events(),True)
    train=[r for r in data if r['work']<=3]
    model=law.fitted()
    fresh,_=fit(train)
    assert all(model[k]==v for k,v in fresh.items())
    assert not any(doc['gates'][k] for k in ('width_ms','share','middle_ms','gaps_ms'))
    # No foreknowledge of the next performed onset or release is supplied.
    draws=law.distribution()
    assert abs(sum(r['mass'] for r in draws)-1)<1.e-12
    for j,t in enumerate(draws):
        assert t==law.draw((j+.5)/12)
        a,b,c=t['offsets']
        assert a==0 and min(b,c-b)>=.008 and .048<=c<=.24
    args=next(r['args'] for r in data if r['n']>=3)
    assert all(law.predict(*args,arm=k) for k in (*ARMS,'median'))
    for bad in [dict(held=True),dict(direction='down'),dict(direction='alternate')]:
        assert law.predict(*args,**bad) is None and law.draw(.5,**bad) is None
    for keys in [(60,64),(60,60,64),(60,64,73)]:
        assert law.predict(keys,48,1,.7,False) is None
    check={}
    for work in (4,5):
        test=[r for r in data if r['work']==work]
        held={}
        for m in sorted(set(r['player'] for r in test)):
            sample=[r for r in test if r['player']==m]
            others=[r for r in train if r['player']!=m]
            assert not any(r['player']==m for r in others)
            reduced,_=fit(others)
            held[m]=distributions(sample,reduced)
        original=doc['strict']['works'][str(work)]
        means={}
        for name in ('even','editorial','median','empirical','independent'):
            means[name]={k:statistics.mean(d[name][k] for d in held.values()) for k in ('width_ms','share','gaps_ms')}
        checks={}
        for k in ('even','independent'):
            checks[k]=sum(a['empirical']['gaps_ms']<a[k]['gaps_ms'] for a in held.values())
        wins={}
        for mode in ('shared','unseen'):
            wins[mode]={}
            for arm in ('full','prior','hidden'):
                wins[mode][arm]={key:sum(p[mode][arm][key]<p[mode]['even'][key] for p in original['musicians'].values())
                    for key in ('width_ms','share','middle_ms','gaps_ms')}
        print(work,means['empirical'],means['independent'],checks,wins)
        check[work]=dict(performer_held=held,means=means,energy_wins=checks,point_wins=wins)
    save('checks.json',dict(results=sha(D/'results.json'),test=sha(Path(__file__)),plan=sha(D/'SENSITIVITY.md'),
                                 works=check,draws=len(draws),bounds=True))

if __name__=='__main__':main()

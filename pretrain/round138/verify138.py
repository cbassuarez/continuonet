"""Every issued predecessor, performed return, provenance pin and playback witness."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/('round'+v))for v in ('138','137','129','125','119','104')]
from verify125 import folder,check,matches,ordinary,read,streams
from verify119 import sequence,SOURCE
from check129 import generate
import new137,crossing138,latency138

def load(v,stem):
    return json.loads(gzip.decompress((L/('round'+str(v))/(stem+'.json.gz')).read_bytes()))

def spec(v):return read('candidate',folder(str(v)))

def progression():
    panels={};counts=Counter();wins=Counter()
    for tag in 'case fresh later reserve minor transfer'.split():
        versions=[128]+list(range({'minor':133,'transfer':136}.get(tag,129),139))
        jobs=list(generate(tag))
        assert len(jobs)==(4 if tag=='case'else 224)
        report=panels[tag]=dict(inputs=sha256(json.dumps(jobs,sort_keys=True).encode()).hexdigest(),rounds={})
        previous=None
        for v in versions:
            doc=load(129,f'{v}-{tag}')
            assert spec(v)['after_sha256']==doc['source']
            data=doc['jobs']
            assert len(data)==len(jobs)and set(data)=={k for k,a,b in jobs}
            prior=sum('prior'in x for x in data.values())
            issued=sum('midi'in x for x in data.values())
            report['rounds'][str(v)]=dict(issued=issued,noPreview=prior,noReturn=len(jobs)-prior-issued)
            if previous:
                for k,x in previous.items():
                    if 'midi'in x:assert x==data[k],(tag,v,k)
                    if 'before'in x:assert x['before']==data[k]['before']
            else:first=data
            previous=data
        assert all('midi'in r for r in data.values())
        if tag=='case':
            assert all('failed'in x for x in first.values())
            assert [data[k]['pause']for k,_,_ in jobs]==[48,0,0,0]
            assert data['reported-94885']['motions']==[[[0,3840,71,2],[3840,5385,69,1]]]
            continue
        for k,x in data.items():
            old=first[k]
            counts.update(pairs=1,contacts=x['contacts'],unchanged='midi'in old,
                         fixedPrior='failed'in old,newPreview='prior'in old,steps=bool(x['motions']))
            if 'midi' not in old:wins[k.split('-')[0]]+=1
            for feature in ('timing','early','head','forecast','fixed','verified','owed','grip'):
                counts[feature]+=feature in x
    assert counts['pairs']==1120 and counts['unchanged']==916
    assert counts['newPreview']==counts['forecast']==19 and counts['fixedPrior']==185
    return dict(panels=panels,totals=counts,recovered=wins)

def other(vs,source,name,fn):
    raw=list(fn())
    inputs=sha256(json.dumps(raw).encode()).hexdigest()
    count={};previous=None
    for v in vs:
        doc=load(source,f'{v}-{name}')
        assert doc['checkpoint']==spec(v)['checkpoint'] and doc['inputs']==inputs
        data=doc['rows']
        assert len(data)==len(raw) and set(data)=={k for k,a,b in raw}
        for k,row in data.items():
            row.pop('elapsed',None)
            if previous:
                old=previous[k]
                assert row['before']==old['before']
                if 'midi'in old:assert row==old
                elif 'midi'in row and v==138:assert row['evaded']['motions']
        count[str(v)]=sum('midi'in row for row in data.values())
        previous=data
    assert count['138']==len(data)
    if name=='crossing':
        assert doc['rejected']==dict(negative=138)
        assert not any(k.startswith('tonic-')and 'evaded'in r for k,r in data.items())
    return dict(inputs=inputs,issued=count,negative=doc.get('rejected',{}))

def browser():
    current=spec(138)
    r=read('routes',D);info=r['info']
    old=folder('128')
    fresh,takes,before,replay,sound=[read(name,D)for name in ('fresh','takes','before','replay','sound')]
    assert not fresh['errors'] and before['checkpoint']==spec(128)['checkpoint']
    assert all(s['checkpoint']==current['checkpoint']for s in (fresh,takes,replay,sound,info))
    assert all(s['session']==info['session']for s in (fresh,replay,sound))
    assert info['entry']=='reader.chains' and info['model']==current['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    assert r['count']==read('routes',old)['count']+len(takes['cases'])
    for field in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[field]==read('routes',old)['info'][field]
    assert takes['cases'].keys()==replay['cases'].keys()
    assert len(sound['windows'])==len(takes['cases'])==7 and len(sound['files'])==16
    for name,f in sound['files'].items():
        assert sha256((L/D.name/(name+'.wav')).read_bytes()).hexdigest()==f['sha256']
    count=Counter(routes=r['count'])
    for ident,t in takes['cases'].items():
        label=t['label']
        window,=[s for s in sound['windows']if s['label']==label]
        hit=replay['cases'][ident]
        assert window['rms']>.0005 and window['start']<window['at']==t['arrival']<window['end']
        assert hit['contacts']==t['contacts'] and hit['bass']==t['events'] and hit['maxMs']<2.501
        count.update(cases=1,replayed=hit['contacts'])
        if t['ordinary']:
            x=fresh['observed'][label]
            assert x['identical'] and x['hit']['midi']==t['sha256']==before['cases'][ident]['sha256']
            assert x['maxSeconds']<1.e-8 and x['hit']['notes']==t['contacts']
            assert len(x['struck'])==len(t['witness'])
            count.update(fresh=t['contacts'],sampled=len(x['struck']))
        else:
            proof=t['hand']
            assert proof['events']==t['contacts'] and proof['max_error_s']<1.e-8
            assert proof['witness']==t['sha256'] and sum(z['keys']for z in t['parts'])==t['contacts']
            cfg=load(137,'138-new')['rows'] if t['tag']=='new'else load(129,'138-'+t['tag'])['jobs']
            row=cfg[t['item']]
            assert (row['before'],row['after'],row['midi'])==(t['parts'][0]['hand'],t['parts'][1]['hand'],t['parts'][1]['midi'])
            count.update(joined=t['contacts'])
    return count

def main():
    for v in range(129,139):
        current,parent=str(v),str(v-1)
        if v in (131,137,138):
            check(current,parent)
            assert not any(matches('128',current).values())
        else:ordinary(folder(current),folder(parent))
    streams('129')
    result=progression()
    result.update(phrases=other((128,137,138),137,'new',new137.cases),
                  crossings=other((137,138),138,'crossing',crossing138.tests),browser=browser())
    print(result['totals'],result['recovered'],result['browser'],flush=True)
    result['sequential']=latency138.analyze()
    result['latency']=latency138.analyze(tag='paired')
    path=D/'proof.json'
    if '--write'in sys.argv:path.write_text(json.dumps(result,indent=1)+'\n')
    assert json.loads(path.read_bytes())==result
if __name__=='__main__':main()

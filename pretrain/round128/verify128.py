"""Rebuild the three readers and compare actual notes, predicted pulses, and the site's sampler."""
from pathlib import Path
from collections import Counter
from statistics import median
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/('round'+v))for v in ('126','125','119','120')]
from observe126 import read,save,digest
from verify125 import check,folder,matches,ordinary,live,streams
from verify119 import read as data

def summarize(samples):
    def combined(field):
        c=Counter()
        for row in samples:c.update(row[field])
        return c
    def center(field):return round(median(row[field] for row in samples),2)
    return dict(readings=len(samples),contacts=sum(row['contacts']for row in samples),
        attacks=median(row['attack']['attacks']for row in samples),gapMs=center('gap'),
        durationMs=round(sum(row['duration']for row in samples),2),belowMs=round(sum(row['dry']for row in samples),2),
        overThreeSeconds=sum(row['dry']>3000 for row in samples),
        **{key:combined(key)for key in ('attack','grouped','hands','timing')})

def report(v):
    out={}
    for tag in ('known','other','meter','long','late'):
        old=read('125',tag);current=read(v,tag);withdraw=read(v,tag,'ablate')
        for rows in (old,current,withdraw):
            assert list(rows)==list(old)
            for k,z in rows.items():
                assert 'failed'not in z
                assert all(z[t]==old[k][t]for t in ('written','bass'))
                assert not any(z['hands'].get(t,0)for t in ('lost','liftMiss','unsupported'))
                if z['timing']:assert z['timing']['trials']==z['timing']['exact']
        def distance(a,b):
            return {key:sum(row[key]!=b[k][key]for k,row in a.items())
                    for key in ('midi','rhythm','voiced','written','bass')}
        t=out[tag]=dict(source=digest(current),control=digest(old),ablation=digest(withdraw),
            total=summarize(list(current.values())),old=summarize(list(old.values())),
            changed=distance(old,current),timingEffect=distance(withdraw,current))
        if tag in ('known','other','late'):
            t['by']={}
            for family in ('pedal','moving'):
                def sub(rows,level):
                    return [z for k,z in rows.items()if k.startswith(family)and (not level or k.endswith('-'+str(level)))]
                for level in (0,25,50,75,100):
                    t['by'][family+str(level or '')]=[summarize(sub(rows,level))for rows in (old,current)]
        t['gaps']={k:r['dry'] for k,r in current.items()if r['dry']>3000}
    return out

def prefix_and_order():
    out={}
    for tag in ('known','other','meter','long'):
        first=read('126',tag);second=read('127',tag);third=read('128',tag)
        assert set(first)==set(second)==set(third)
        assert all(row['midi']==second[k]['midi']for k,row in first.items())
        affected={k:row['timing']['prefix']for k,row in first.items()if row['timing'].get('prefix')}
        recovered={}
        for k,r in third.items():
            assert all(r[name]==first[k][name]for name in ('written','bass'))
            if r['midi']!=second[k]['midi']:
                recovered[k]=[[z['attack']['attacks'],z['gap'],z['dry']]for z in (second[k],r)]
                assert r['dry']<second[k]['dry']
        out[tag]=dict(prefix=affected,recovered=recovered)
    return out

def main():
    check('126','125')
    ordinary(folder('127'),folder('126'))
    check('128','127')
    for v in ('126','128'):
        diff=matches('121',v)
        assert all(not diff[t]for t in ('wanted','played','sounded'))
        print('section changes',v,diff)
    for name,results in [('timing',report('128')),('recheck',prefix_and_order())]:
        if '--record'in sys.argv:save(D/(name+'.json'),results)
        assert json.loads(json.dumps(results))==data(name,D)
    result=data('timing',D)
    for panel in ('other','late'):
        for field in ('attack','grouped'):
            a,b=[x[field]for x in result[panel]['by']['pedal']]
            assert b['repeat3']/b['total3']<a['repeat3']/a['total3']
            assert b['attacks']>=a['attacks']
    assert streams('128')['examples']['pedal']['now']==4
    print('R128',dict(live(D,folder('122'),L/'round128')))
if __name__=='__main__':main()

"""Audit the deliberately overfull trial as an independent, reproducible negative."""
from pathlib import Path
from statistics import median
from hashlib import sha256
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round119')]
from verify119 import ordinary,study,inspect,read as read119
from hands120 import read as profiles,summarize
from panel120 import L,requests,save
def read(name,d=D):return read119(name,d)
def compare(v):
    all_cases={}
    for n in ('119',v):
        packet=read(n+'-panel',L)
        assert packet['checkpoint']==read('candidate',D.parent/('round'+n))['checkpoint']
        rows=profiles(n)
        assert set(packet['cases'])=={k for k,c,w in requests()}
        for k,z in packet['cases'].items():
            r=rows[k]
            assert r['midi']==z['midi']and r['written']==z['written']
        all_cases[n]=packet['cases']
    a,b=all_cases.values()
    for k,r in a.items():
        assert r['written']==b[k]['written']and r['cadence']==b[k]['cadence']
        if k.startswith(('quick','light-0','long-0','omit-all')):assert r['midi']==b[k]['midi']
    def tally(g):
        def mid(name):return median(row[name]for row in g)
        def total(name):return sum(row[name]for row in g)
        return dict(n=len(g),contacts=total('contacts'),right=mid('total'),gap=mid('gap'),released=mid('hole'),
            taps=total('taps'),runs=mid('longest'),turns=total('turns'),triples=total('triples'))
    by={name+level:[tally([r for k,r in cases.items()if k.startswith(name+'-')and k.endswith('-'+level)])
                       for cases in (a,b)]for name in ('pedal','single')for level in ('50','75','100')}
    return dict(groups=by,same=sum(a[k]['midi']==b[k]['midi']for k in a),
        rows=len(b),contacts=sum(z['contacts']for z in b.values()),digests={k:r['midi'] for k,r in b.items()})
def main():
    old=D.parent/'round119'
    ordinary(D,old)
    assert read('responses')==study('120')and read('styles')==inspect('120')
    assert read('hands',old)==summarize('117','119') and read('hands')==summarize('119','120')
    for file,digest in [('passaggi.py','516996cef8b5d1e8ac3bd54647efd2e031cdb85aa535df6fd2b3110e8ed7d008'),
        ('passaggio_model.json','2213baf11e8ad688a12170b74d25dc19b94864139798782521ec8dba7b2d3e36'),
        ('cell_timing.json','03e429943b5d62ca47c7c7748b6cd23c70cf81bf8d6cbd3344e9c8045f82b9aa')]:
        assert sha256((L/'import'/file).read_bytes()).hexdigest()==digest
        if file.endswith('json'):assert sha256((D/file).read_bytes()).hexdigest()==digest
    result=compare('120')
    if '--record'in sys.argv:save(D/'comparison.json',result)
    assert read('comparison')==result
    assert read('responses')['counts']['chaconne']['versusPassacaille']<read('responses',old)['counts']['chaconne']['versusPassacaille']
    assert all(y['gap']<x['gap']and y['right']>x['right']for x,y in result['groups'].values())
    print('R120',result['rows'],result['contacts'],result['same'])
if __name__=='__main__':main()

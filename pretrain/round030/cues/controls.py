"""Secondary same-activity comparisons from two distinct approved strokes of one source."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from itertools import combinations
from run import HERE,reader,strokes24,assess,compare,load,save,pin

pairs=load(HERE/'pairs.json')
controls=[]
for index,item in enumerate(pin['cases']):
    variants=[r for r in pairs if r['index']==index]
    for a,b in combinations(variants,2):
        if a['flags'][1]!=b['flags'][1]:continue
        source=reader.chains(**item['cfg'])
        def check(arm):
            p=strokes24.apply(source,arm['mode'],event=item['k'])
            assert p['strokes24']['applied']
            r=assess(p,item)
            assert r['sha256']==arm['sha256'][1] and r['after']==arm['after'][1]
            assert r['features']==arm['features'][1]
            return r
        data=compare(check(a),check(b),item['cfg'],item['k'])
        assert not data['changed'] and data['features'][0]==data['features'][1]
        assert data['outside']==a['outside']==b['outside']
        assert data['sha256'][0]!=data['sha256'][1] and data['after'][0]!=data['after'][1]
        controls.append(dict(item,**data,index=index,modes=[a['mode'],b['mode']]))
assert [r['index'] for r in controls]==[2,66,67,70]
save(HERE/'controls.json',controls)
print('Real stroke controls',[(r['index'],r['modes'],r['flags']) for r in controls])

"""Reconcile the first R056 replay with the final accepted-input replay."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import D,OUT,fixtures,sequence,audit,write

PINS={'results.json':'e9e460b67ef88ed9b6c8a112d29c32653d400521b70eaa2b9d6a53e38ea152b5',
      'changed.json':'0c26af4bf7756cceff5150376026437ce0a32409c77458a4a14d8fd5a088f532',
      'direct.json':'5e8554eb3ecec27d6f27b14f9f579a5adc008dca977b4693ea6685e001d120bb',
      'bridge.json':'847c38df7720f798d189b7f11f24af73ec9b9c8215ab45d1875b52182afb1c36'}

def load(p,first):
    raw=p.read_bytes()
    if first:assert audit.hash_bytes(raw)==PINS[p.name]
    return json.loads(raw)

def report(first):
    d=D/'initial' if first else D
    out=OUT/'initial' if first else OUT
    result=load(d/'results.json',first)
    assert result['driver']==audit.hash_bytes((D/'run.py').read_bytes()) and result['passed']
    rows={k:load(out/(k+'.json'),first) for k in ('direct','bridge')}
    assert sequence(rows['direct'])==result['direct']['after']
    assert audit.digest([r['response'] for r in rows['bridge']])==result['bridge']['after']
    return result,rows,load(d/'changed.json',first)

def main():
    a,x,c=report(True)
    b,y,d=report(False)
    assert b['candidate']==audit.hash_bytes((D.parent/'candidate.json').read_bytes())
    assert b['prior']==a['prior'] and a['pins']==b['pins'] and a['adapter']==b['adapter']
    result=dict(initial=a['player'],final=b['player'],initial_pins=PINS,changed_cases_same=c==d)
    for k in ('direct','bridge'):
        changes=[]
        for before,after in zip(x[k],y[k],strict=True):
            assert all(after[p]==before[p] for p in ('label','seed','i'))
            if before!=after:
                changes.append(dict(i=after['i'],fields=sorted(f for f in before.keys()|after.keys()
                                    if before.get(f)!=after.get(f))))
        result[k]=dict(same=len(x[k])-len(changes),different=changes)
    cases,_=fixtures()
    result['compound_indices']=[i for i,(case,e) in enumerate(cases)
        if case['config']['meter'] in ('6/8','9/8','12/8')]
    result['distinct_changed_texts']=len({cases[i][0]['config']['text'] for i in b['direct']['changed']})
    write(D/'compare.json',result)
    print(result['direct'],result['bridge'],result['changed_cases_same'])
if __name__=='__main__':main()

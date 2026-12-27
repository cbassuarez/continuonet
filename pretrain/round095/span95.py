"""Limit how far a short return can expand. Only grouped statistics leave memory."""
import json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
BASE=D.parent/'round092'
sys.path.insert(0,str(BASE))
from fit92 import importance,read,samples,digest
def quantile(rows):
    weighted=sorted(zip([r['total']for r in rows],importance(rows),strict=True))
    total=0.
    for span,w in weighted:
        total+=w
        if total>=.75-1.e-12:return round(span,6)
    raise AssertionError('empty study')
def freeze():
    data=json.loads((BASE/'choice.json').read_bytes())
    assert data['inputs']==digest(BASE/'contacts.json') and data['script']==digest(BASE/'fit92.py')
    assert json.loads((BASE/'contacts.json').read_bytes())['source']==digest(BASE/'contacts92.py')
    rows=samples(read(),{1,2,3})
    assert len(rows)==164
    def cross(idx):
        return sorted(quantile([r for r in rows if r['tag'][idx]!=h])for h in set(r['tag'][idx]for r in rows))
    return dict(n=len(rows),capMs=quantile(rows),withoutOnePlayer=cross(1),withoutOneWork=cross(0),
        plan=digest(D/'PLAN.md'),code=digest(Path(__file__)),base=digest(BASE/'choice.json'))
if __name__=='__main__':
    result=freeze()
    print(result)
    (D/'span.json').write_text(json.dumps(result,indent=1)+'\n')

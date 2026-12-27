"""Restore the ignored fit on a new checkout, only if the frozen digest agrees."""
import sys,json,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit154 import D,L,pins,fit,rows,read,digest,sha256,main
from observe154 import path
def restore():
    dev=json.loads((D/'development.json').read_bytes())
    assert dev['pins']==pins()
    assert digest(path('fit'))==json.loads((D/'fit-counts.json').read_bytes())['sha256']
    out=L/'weights.json.gz'
    if not out.exists():
        obj=fit(rows(read('fit')))
        b=gzip.compress(json.dumps(obj,sort_keys=True,separators=(',',':')).encode(),mtime=0)
        assert sha256(b).hexdigest()==dev['weights']
        with out.open('xb')as g:g.write(b)
    assert digest(out)==dev['weights']
    main()
if __name__=='__main__':restore()

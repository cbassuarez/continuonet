"""R071 precision experiment repeated on the final spelling and the literal worker score."""
from pathlib import Path
import sys,json
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parents[1]/('round'+r+'/hand'))for r in ('071','073')]
import ablate71 as ab, batch71 as batch
from transfer73 import data
OUT=D.parents[2]/'local/round075/hand'
def collect(bits,names):
    m=ab.bank()
    ab.earlier.init('075')
    with patch.object(batch,'OUT',OUT):
        for name in names:
            if bits==8:batch.batch('075',name,ab.cases)
            else:
                with ab.fixed(m[bits]):batch.batch('075',name,ab.cases,ab.mode(bits,m))
def compare():
    # Compare precision within R075 first. Keep the independent R073 comparison
    # including the one D-minor shorthand disagreement, for the spelling repair.
    discrepancies=[]
    def read(v,name,fn,mode):
        assert v=='071'
        rows=batch.read('075',name,fn,mode)
        if mode is None:
            for (tag,c),x,y in zip(fn(name),rows,data('073',name),strict=True):
                assert x['response']==y['response']and x['issues']==y['issues']
                if x['raw']==y['raw']:
                    assert x['rows']==y['rows']
                else:
                    discrepancies.append(dict(name=name,seed=c['seed'],now=x['raw'],prior=y['raw'],
                        contacts=[len(x['rows']),len(y['rows'])],spellings=[x['slots'][7]['text'],y['slots'][7]['text']]))
        return rows
    with patch.object(batch,'OUT',OUT),patch.object(ab,'HERE',D),patch.object(ab,'read',read),patch.object(ab,'spec',lambda v:batch.spec('075')):
        ab.compare(ab.GROUPS)
    checks=json.loads((D/'precision.json').read_bytes())
    assert checks['calibration']==json.loads((D.parents[1]/'round071/hand/precision.json').read_bytes())['calibration']
    assert checks['archive']==batch.spec('075')['after_sha256']
    assert [(r['name'],r['seed'])for r in discrepancies]==[('key',748258)]
    (D/'shorthand.json').write_text(json.dumps(discrepancies,indent=1)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='check':compare()
    else:collect(int(sys.argv[1]),sys.argv[2:]or ab.GROUPS)

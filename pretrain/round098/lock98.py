"""Bind the selected estimator and comparisons before the transfer editions are opened."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from train98 import pins,dump,params,digest,load
def sealed():
    results=load(D/'selection.json')
    assert results['pins']==pins()
    key=results['decisions']['selected']
    winner=results['fits'][key]
    assert key=='9801-long' and not results['decisions']['adapted']
    for name,info in results['fits'].items():params(name,info)
    return dict(code=digest(Path(__file__)),choice=digest(D/'selection.json'),
        prediction=key,weights=winner['weights'],parameters=winner['parameters'],
        baselines=['9801-meter','9801-bass','9801-last','9801-history','9801-short'],
        controls=['displace','shuffle','reset'],checks=['check','strict'],
        rule='Same frozen rhythm and auxiliary losses, by work, overall and on held basses. No refit on transfer.')
if __name__=='__main__':
    result=sealed();dest=D/'lock.json'
    if dest.exists():assert result==load(dest)
    else:dump(dest,result)
    print(result['prediction'],result['weights'])

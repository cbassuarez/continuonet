"""Post hoc only. The two strongest mean gate contrasts in triple meter per head-1 comparison."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s

def extra():
    return [(k,seed,'3/4') for k in (1,3) for seed in range(50121,50133)]

if __name__=='__main__':
    assert s.sha(s.PLAYER.with_suffix('.zip').read_bytes())==s.ZIP
    s.start()
    for job in extra():
        r=s.one(job)
        if r[1]!='same':print(r)

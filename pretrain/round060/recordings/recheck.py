"""Recompute aggregate timing statistics from the original audio for a fixed subset."""
import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen,magna
from screen import OUT,HERE,TRAIN,VALID
cases=TRAIN+VALID+['i15_71697','m15_cbooth-buxtehudes_07','m15_jjohnson-telemann_08','m15_kmcintosh-boismortier_12']
with tempfile.TemporaryDirectory(dir=OUT) as temp:
    screen.OUT=Path(temp)
    for k in cases:
        screen.analyze(k,magna.local if k.startswith('m') else screen.source)
        assert (OUT/(k+'.json')).read_bytes()==(screen.OUT/(k+'.json')).read_bytes(),k
print('Identical statistics for',len(cases),'source files')

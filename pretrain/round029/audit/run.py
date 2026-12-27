"""Run all three audit stages against the specified extracted R029 directory."""
from pathlib import Path
import os,subprocess,sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: run.py PATH_TO_EXTRACTED_R029')
    player=Path(sys.argv[1]).resolve()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',
             OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for script in ('capture','audit','report'):
        subprocess.run([sys.executable,'-IB',str(HERE/(script+'.py')),str(player)],check=True,env=env)

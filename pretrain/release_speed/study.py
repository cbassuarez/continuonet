"""Native study for the ordinary R165 reader. Run with -IB."""
import os, sys, time, tempfile, contextlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'release')]
import build
PIN='148e2c6cee226f148d0ed897449a0a308776179058c7251424d779447c817c7e'
FORM=(
 ('short_c','C', 'C3*3 | E3:6*3 | A2*3 | G2*3 | C3*3', 82,1,3),
 ('short_d','Dm','D3*2 | G2*2 | F3:6*2 | A2:#*2 | D3*2',74,1,2),
 ('long_g','G','G2*3 | B2:6*3 | E3*3 | C3*3 | A2*3 | D3*3 | G3*3 | C3*3 | E3:6*3 | A2*3 | D3*3 | G2*3',85,1,3),
 ('long_f','F','F3*2 | D3*2 | G2*2 | A2:6*2 | Bb2*2 | G2*2 | C3*2 | F2*2',80,2,2),
)
def cases(start):
 for j,(name,key,text,bpm,passes,meter)in enumerate(FORM):
  for k,instrument in enumerate(('harpsichord','organ')):
   opts=dict(text=text,key=key,bpm=bpm,passes=passes,meter=meter,seed=start+2*j+k,instrument=instrument)
   yield name+'_'+instrument,opts
@contextlib.contextmanager
def stage():
 with tempfile.TemporaryDirectory(dir=HERE)as tmp:
  folder=Path(tmp)/'player'
  parent=build.stage('165','165',True,folder)
  assert parent['after_sha256']==PIN
  sys.modules.pop('compact_bank',None)
  with contextlib.chdir(folder):
   sys.path.insert(0,str(folder))
   yield folder
   sys.path.pop(0)
if __name__=='__main__':
 with stage() as folder:
  t=time.perf_counter()
  import reader
  print('import',time.perf_counter()-t)
  for name,opts in cases(76800):
   t=time.perf_counter()
   try:
    p=reader.chains(**opts)
    print(name,opts['seed'],len(p['actions']),round(time.perf_counter()-t,4),flush=True)
   except Exception as ex:print(name,type(ex).__name__,str(ex)[:100],round(time.perf_counter()-t,4),flush=True)

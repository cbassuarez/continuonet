import io,sys,cProfile,pstats,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,stage,cases
with stage():
 import reader
 for name,opts in cases(76800):
  reader.chains(**opts)
 for group in ('short','long'):
  profile=cProfile.Profile()
  for start in (76808,76816):
   for name,opts in cases(start):
    if not name.startswith(group):continue
    try:
     result=profile.runcall(reader.chains, **opts)
     print(name,opts['seed'],len(result['actions']))
    except Exception as e:print(name,opts['seed'],type(e).__name__)
  stream=io.StringIO()
  stats=pstats.Stats(profile,stream=stream).strip_dirs().sort_stats('time').print_stats(50).sort_stats('cumulative').print_stats(110)
  (HERE/(group+'.txt')).write_text(stream.getvalue())

import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,stage,cases
with stage() as f:
 path=f/'voice12.py'
 txt=path.read_text().replace("        masses=[];X=[];cache={};t=self.a;end=self.b", """        masses=[];X=[];cache={};t=self.a;end=self.b
        keys={(c['keys'][0],c['attack'],c['a'],c['previously']) for c in cands}
        meter_counts.append((len(cands),len(keys),len({c['attack'] for c in cands}),len({c['keys'][0] for c in cands})))""")
 path.write_text(txt+'\nmeter_counts=[]\n')
 import reader,voice12,ornament11,inflect13
 from collections import Counter
 for name,opts in cases(76800):
  reader.chains(**opts)
 for group in ('short','long'):
  voice12.meter_counts.clear()
  fams=Counter();runs=Counter()
  family,run=ornament11.family,inflect13.run
  def check(steps):
   fams[tuple(steps)]+=1
   return family(steps)
  def checkrun(steps):
   runs[tuple(steps)]+=1
   return run(steps)
  ornament11.family=check;inflect13.run=checkrun
  for start in (76808,76816):
   for name,opts in cases(start):
    if not name.startswith(group):continue
    reader.chains(**opts)
  ornament11.family=family;inflect13.run=run
  print(group,tuple(map(sum,zip(*voice12.meter_counts))), 'slot count',len(voice12.meter_counts), 'fams',sum(fams.values()),len(fams),'runs',sum(runs.values()),len(runs))

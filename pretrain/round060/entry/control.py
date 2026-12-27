"""Recreate the fixed score-only comparison for the R059 playback probe."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import D,train,examples,entry60
out=D.parents[2]/'local/round060/entry'
out.mkdir(parents=True,exist_ok=True)
rows,histories=examples()
train_rows=[r for r in rows if r['binary'] and r['tag'][0]<=3]
assert len(train_rows)==1139 and all(abs(float(x)-y)<1e-12 for x,y in zip(train(train_rows,'both')['coef'],entry60.fitted()['coef'],strict=True))
score=train(train_rows,'score')
(out/'score.json').write_text(json.dumps(score))

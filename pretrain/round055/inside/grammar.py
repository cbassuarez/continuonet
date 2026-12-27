"""Counterexamples to relaxing all local boundaries; no performance generation."""
import os,sys,runpy,json
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import check,PLAYER,LOCAL,ROOT,D,variant,read,panel,fp,digest,requests
check()
stage=LOCAL/'final'
os.chdir(stage)
sys.path.insert(0,str(stage))
import decisions
from r028.ground28 import written
from r023.phrases.phrases23 import audit
prior=runpy.run_path(str(PLAYER/'r028/ground28.py'))['written']

def parse(cfg):
    meter=cfg.get('meter',3)
    q=float(Fraction(str(meter))*4) if '/' in str(meter) else float(meter)
    score,sl,*_=decisions.written(cfg['text'],cfg['key'],q,cfg.get('bass'),cfg.get('passes',1),cfg.get('finish'))
    return dict(key=cfg['key'],meter=q,structure=[vars(s) for s in sl],bass_inferred=score['inferred'])

def compare(cfg):
    p=parse(cfg)
    a,b=prior(p,{}),written(p,{})
    assert all(b.get(i)==v for i,v in a.items())
    return sorted(set(b)-set(a))

cfg=variant(14,'V','same')
p=parse(cfg)
assert compare(cfg)==[5]
assert written(p,{})[5]['clause']=='before-tonic'
assert audit(p)['rows'][-1]['reason']=='direct-tonic' and not audit(p)['landings']
def alter(old,new):
    assert old in cfg['text']
    return parse(dict(cfg,text=cfg['text'].replace(old,new)))
neg={}
neg['passing']=parse(dict(cfg,text=cfg['text']+' | G2*4'))
neg['wrong_tonic']=alter('| D3*4','| E3*4')
neg['inversion']=alter('| D3*4','| D3:6*4')
neg['other_figure']=alter('Bb2:763','Bb2:6')
neg['implicit_root']=alter('A2:85#3','A2:5#3')
neg['broken_fifth']=alter('A2:85#3','A2:8b5#3')
neg['split_slot']=alter('A2:85#3','A2:85#3-853')
neg['altered_root']=alter('| D3*4','| D#3*4')
neg['wrong_spelling']=alter('Bb2:763','A#2:763')
neg['major_key']=dict(p,key='D')
neg['bass_inferred']=dict(p,bass_inferred=True)
for i in (5,6,7):
    q=deepcopy(p)
    del q['structure'][i]['bass']
    neg[f'missing_bass_{i}']=q
for k,s in neg.items():assert not written(s,{}),k
assert not written(p,{6:'pass'})
assert not written(dict(p,round024={'details':{'approaches':[]}}),{})
assert written(parse(variant(14,'v','same')),{})[5]['degree']=='v'
assert compare(variant(4,'V','same'))==[5] and compare(variant(4,'v','same'))==[5]
assert compare(variant(14,'V','double'))==[5,13]
assert compare(variant(14,'V','terminal'))==[]
assert compare(variant(14,'V','split'))==[] and compare(variant(14,'V','return'))==[]
# Check every distinct score of the R054 behavior and trials panels.
behavior=read(ROOT/'pretrain/round054/behavior/panel.json')
def walk(q):
    if isinstance(q,dict):
        if 'text' in q:yield q
        else:
            for z in q.values():yield from walk(z)
    elif isinstance(q,list):
        for z in q:yield from walk(z)
audit_sets={}
for name,src in [('behavior',behavior),('trials',panel)]:
    cases=list(walk(src))
    hits=[(j,compare(c)) for j,item in enumerate(src) for c in walk(item) if compare(c)]
    audit_sets[name]=dict(n=len(cases),changed=hits)
    assert len(hits)==(0 if name=='behavior' else 2)
report=dict(script=digest(D/'grammar.py'),controls=list(neg)+['pass','unmarked_completed_reading'],
            disabled_classifier='direct-tonic',panels=audit_sets)
(D/'grammar.json').write_text(json.dumps(report,indent=1)+'\n')
print(report)

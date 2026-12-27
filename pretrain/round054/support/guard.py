"""One exposed witness, its native hand export, plus synthetic guard negatives."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'arrival')]
import capture as c
c.init()
import reader,support54 as s

cfg=c.read(c.paths['prior'])[22]['cfg']
p=reader.chains(**cfg)
src=s.keyaudit.decode(reader.verified53(p))
need=s.join29.sevenths(p,None)
site,=s.candidates(p,need)
i,rank,action,assignment,probe=site
q=s.apply(p)
digest=sha256(reader.verified53(q)).hexdigest()
assert q is not p and s.apply(q) is q
result=dict(script=c.digest(D/'guard.py'),module=c.digest(D/'support54.py'),archive=c.PIN,
            source=p['round024']['sha256'],changed=digest)
try:
    s.attempt(p,src,need,site,s.tick(p['structure'][i]['t']))
except ValueError as error:
    result['downbeat']=str(error)
    assert result['downbeat']=='continuous fingering'
else:
    raise AssertionError('The downbeat should fail the unchanged fingering check')

# A direct native hand export must contain the corrected onset, with no edits.
sent=s.join29.judge(q,{},None,None)
actual=sent['after']['body']['physical']['rows']
assert sent['source']==digest and not sent['edits'] and not sent['pause_ms']
assert Counter(map(s.ledger24.canonical,actual))==Counter(map(s.ledger24.canonical,q['fingering']['assignments']))
result['export']=dict(contacts=len(actual),edits=sent['edits'],pause=sent['pause_ms'],source=sent['source'])
held=reader.chains(**cfg,continuation={})
assert reader.verified53(held)==reader.verified53(p)
assert s.apply(held) is held and held['round024']['join29']['source']==result['source']
result['existing_export_untouched']=True

# These are branch probes, not complete plausible native readings.
identity=[]
for kind in ('unnamed','moving','tied','transfer','omit','memory42','answer38','pince','strokes24','remember','clauses'):
    t=deepcopy(p)
    tr=t['round024']
    line=t['voicelines'][i]
    strike=t['actions'][p['actions'].index(action)]
    if kind=='unnamed':line.pop('supports')
    elif kind=='moving':strike.update(kind='strand')
    elif kind=='tied':strike.update(through=i+1)
    elif kind=='transfer':t['fingering']['assignments'][p['fingering']['assignments'].index(assignment)]['transfer']=[]
    elif kind=='omit':tr['omit']=[i]
    elif kind=='memory42':tr[kind]=dict(status='accepted')
    elif kind=='remember':tr['remembered']=dict(request=True)
    elif kind=='clauses':tr['clauses']=[i]
    else:tr[kind]={}
    tr['evidence']=s.ledger24.evidence(t)
    before=s.ledger24.canonical(t)
    assert s.apply(t) is t and s.ledger24.canonical(t)==before,kind
    identity.append(kind)
result['synthetic_declined']=identity

refused=[]
for kind in ('action','fingering','trajectory','voice','trace'):
    t=deepcopy(q)
    if kind=='action':t['actions'][0]['end']+=1/960
    elif kind=='fingering':t['fingering']['assignments'][0]['finger']=0
    elif kind=='trajectory':t['trajectory'][i]['observed']=-1
    elif kind=='voice':t['voicelines'][i]['heard_beats']=[]
    else:t['round024']['support54']['after']-=1
    try:reader.verified53(t)
    except ValueError:refused.append(kind)
    else:raise AssertionError(kind)
result['synthetic_tamper_rejected']=refused
assert s.ledger24.canonical(s.apply(p))==s.ledger24.canonical(q)
result['identical_repeat']=True
(D/'guards.json').write_text(json.dumps(result,indent=1)+'\n')
print(result)

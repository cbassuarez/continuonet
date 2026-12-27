"""Compare both parts of the rule before changing the shared reader."""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent;L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round077')]
import terminal77 as sample
import sixth80
def install(arm,stack):
    import decisions,cadence9
    old=cadence9.plan
    def plan(sl,*a,**kw):
        result=old(sl,*a,**kw)
        for u,v in zip(sl,sl[1:]):
            if sixth80.approach(u,v):u.depart80=True
        return result
    stack.enter_context(patch.object(cadence9,'plan',plan))
    if arm in ('grip','both'):
        vocab=decisions.vocabulary
        def guarded(s,*a,**kw):return sixth80.vocabulary(s,vocab(s,*a,**kw))
        stack.enter_context(patch.object(decisions,'vocabulary',guarded))
    if arm in ('ornament','both'):
        omit=cadence9.excluded
        def banned(s):return omit(s)|({s.b%12}if getattr(s,'depart80',False)else set())
        stack.enter_context(patch.object(cadence9,'excluded',banned))
def previous(r):
    t=r['starts'][0]
    return sorted((row['tick'],row['end'],row['pitch'],row['track'],row['finger'],json.dumps(row.get('transfer'),sort_keys=True))
                  for row in r['previous']if row['tick']<t or row['track']!=2)
def problem(r):
    return ('refusal' if 'refusal'in r else 'grip'if 0 in {m%12 for m in r['grips'][-2]}else
            'ornament'if 'doubled departing bass'in r['faults'] else '+'.join(r['faults'])or 'ok')
def assess(rows):
    outcomes=Counter()
    old=sample.read('079','independent')[80:160]
    assert len(rows)==len(old)==80
    for src,fresh in zip(old,rows,strict=True):
        a,b=src['reading'],fresh['reading']
        assert dict(src,reading=b)==fresh
        start,final=map(problem,(a,b))
        outcomes[start+'->'+final]+=1
        if final=='refusal':continue
        if a['raw']!=b['raw']:
            outcomes['changed']+=1;outcomes['changedGood']+=int(start=='ok')
            outcomes['priorOrLower']+=int(previous(a)!=previous(b))
            outcomes['bass']+=int(a['bass']!=b['bass'])
            outcomes['tempo']+=int(a['tempo']!=b['tempo'])
        outcomes['endings']+=int(bool(b['ending']))
        outcomes['lostMotion']+=int(bool(b['misses']))
        outcomes['early']+=int(b['entry'])
        outcomes['wrong']+=int(b['opposite'])
    return outcomes
def run(arm):
    src=sample.run.init('079')
    records=[]
    with ExitStack()as stack:
        install(arm,stack)
        for f,c,d in sample.inputs('sixth'):
            y=sample.capture(c,d,f)
            records.append(dict(family=f,score=c,degree=d,reading=y))
            if not len(records)%20:print(arm,len(records),flush=True)
    summary=assess(records)
    sample.run.write(L/(arm+'.json.gz'),dict(archive=src['after_sha256'],rows=records,summary=summary,
        setup=sample.pan.sha(Path(__file__).read_bytes()),rule=sample.pan.sha((D/'sixth80.py').read_bytes())))
    print(arm,summary)
if __name__=='__main__':
    L.mkdir(exist_ok=True)
    run(sys.argv[1])

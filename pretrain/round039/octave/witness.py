"""One additional private replay to test specificity and refusals, without editing solved notes."""
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run
import commit
from run import t,HERE


def vetoes(gate,prev,live,i,kb):
    """Test only the proposal gate with copies of pre-solve attributes."""
    from cadence11 import MS
    original=live.land[i]
    env=live.e
    def assess(base=prev,slot=i,grip=None,bed=kb,withhold=False,**attrs):
        path=list(env.path)
        if grip is not None:path[i]=grip
        local=SimpleNamespace(organ=env.organ,sl=env.sl,path=path,withhold_octave18=withhold)
        masked=SimpleNamespace(e=local,land={i:dict(original,**attrs)})
        return gate(base,masked,slot,bed)
    # Reject even a free key released 55 ms ago. No action is inserted.
    a=kb.abs(prev['on'])
    busy=SimpleNamespace(abs=kb.abs,keys={prev['key']:dict(onset=a-220*MS,off=a-55*MS)})
    decisions=dict(absent=assess(base=None),withheld=assess(withhold=True),
        earlier=assess(slot=i-1),nonterminal=assess(level='internal'),
        other_grip=assess(grip=prev['grip'][:-1]+(prev['grip'][-1]+12,)),
        new_draw=assess(width_draw=prev['draw']+.001),
        no_reversal=assess(arrival_target=prev['width']),
        stale=assess(base=dict(prev,probability=prev['probability']-.001)),
        recent_release=assess(bed=busy),positive=assess())
    assert decisions==dict(absent='other',withheld='withheld',earlier='other',
        nonterminal='score or grip',other_grip='score or grip',new_draw='draw',
        no_reversal='no reversal',stale='no reversal',recent_release='key unavailable',
        positive='retain')
    return decisions


def main():
    assert __debug__ and sys.dont_write_bytecode
    fixed=json.loads((HERE/'results.json').read_bytes())
    for path in [HERE/'run.py',HERE/'commit.py',HERE/'PLAN.md']:
        assert fixed['pins'][path.name]==t.sha(path.read_bytes())
    failures=t.pinned(t.OUT/'92.json',fixed['pins']['92.json'])
    cfg,ref=next((c,r) for c,r in t.jobs() if r['index']==92)
    t.enter()
    import reader,legacy06,keyaudit
    from r028 import ground28
    handle=ground28.handle
    proposals=[]
    def observe(*args,**kwargs):
        played=handle(*args,**kwargs)
        encoded=legacy06.encode(played)
        proposals.append((t.sha(encoded),keyaudit.decode(encoded)))
        return played
    with t.patch.object(ground28,'handle',observe):
        stock=reader.chains(**cfg)
    assert [s for s,_ in proposals]==[r['midi'] for r in failures['attempts']]
    assert t.sha(reader.verified38(stock))==ref['midi']
    gate=commit.gate
    comparisons=[]
    def inspect(prev,live,i,kb):
        answer=gate(prev,live,i,kb)
        if answer=='retain':
            comparisons.append(vetoes(gate,prev,live,i,kb))
        return answer
    with commit.policy([]),t.patch.object(commit,'gate',inspect):
        trial=reader.chains(**cfg)
    assert comparisons and all(c==comparisons[0] for c in comparisons)
    after=run.check(trial)
    selected=next(r for r in fixed['rows'] if r['index']==92)
    assert t.sha(reader.verified38(trial))==selected['trial']
    expected=tuple(selected['checks']['left_octave'])
    sha,before=proposals[0]
    assert before[1:]==after[1:]
    delta=Counter(after[0])
    delta.subtract(before[0])
    assert delta==Counter({expected:1})
    report=dict(archive=fixed['archive'],index=92,prior_rejected=sha,new_midi=selected['trial'],
        old_contacts=len(before[0]),new_contacts=len(after[0]),
        right_unchanged=sum(h==2 for a,b,m,h in before[0]),only_difference=expected,
        same_clock=True,gate_calls=len(comparisons),gate_controls=comparisons[0])
    print(report)
    (HERE/'witness.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()

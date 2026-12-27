"""Additional analytic bound for the event that either lag changes the winner."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from marginal import coupled,tilted,chance


def across(rows):
    grouped=defaultdict(list)
    for r in rows:
        grouped[r['seed'],r['slot']].append(r)
    probs=[]
    ornament=[]
    for key,items in grouped.items():
        first=items[0]
        # Distinct exercises can reuse a random stream. Keep the first exercise
        # in the frozen order, then compare all admissible old cues within it.
        entered=[r for r in items if r['case']==first['case']]
        assert len(entered)==len({r['lag'] for r in entered})
        assert all(r['logits']==first['logits'] and
            r['correction'][r['old']]==first['correction'][first['old']] for r in entered)
        offsets=[c for r in entered for c in r['correction']]
        # Each score is affine in the scalar offset. If an option wins at both
        # extremes it wins everywhere between them, except probability-zero ties.
        g=coupled(tilted(first['logits'],min(offsets)),tilted(first['logits'],max(offsets)))
        probs.append(g['switch'])
        ornament.append(g['leave'][2]+g['enter'][2])
    return dict(draws=len(grouped),mean=mean(probs),expected=sum(probs),chance=chance(probs),
                ornament=mean(ornament),any_ornament=chance(ornament))


if __name__=='__main__':
    here=Path(__file__).resolve().parent
    data=json.loads((here.parents[2]/'local/round030/power/events.json').read_bytes())
    strict=[r for r in data if any(v['strict'] for v in r['strokes'])]
    result=dict(all=across(data),strict=across(strict))
    (here/'overlap.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print(result)

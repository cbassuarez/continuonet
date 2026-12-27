"""Report ordinary, selected and lower-duty schedules in separate denominators."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections106 import *
def describe(v,group):
    jobs=list(read(v,group))
    failed=sum('failed'in q for k,c,q in jobs)
    assert not failed
    played=[q for k,c,q in jobs if q['played']]
    asked=[q for k,c,q in jobs if q.get('proposal')]
    issue=Counter()
    for q in asked:
        if q['played']:continue
        source=list(q['issues'])
        issue.update([source[0][:65]if source else 'no candidate'])
    def stats(seq):
        return [round(y,4)for y in (min(seq),median(seq),max(seq))]if seq else []
    return dict(requests=pan.fp(list(selection(group))),n=len(jobs),
        denominators=dict(Counter(c['style']for k,c,q in jobs)),
        lower=sum(q['bass']for _,_,q in jobs),contacts=sum(q['reached']for _,_,q in jobs),
        endings=sum(bool(q['ending'])for _,_,q in jobs),intended=len(asked),heard=len(played),
        modes=dict(Counter(q['played']for q in played)),resumed=sum(len(q['runs'])>1 for q in played),
        whole=sum(q['whole']for q in played),firstIssue=dict(issue),
        bar=dict(Counter(q['sounded']for q in played if q['sounded'])),
        attacks=sum(q['n']for q in played),gapsMs=stats([g for q in played for g in q['gaps']]),
        spanSeconds=stats([q['seconds']for q in played]),playedFraction=stats([q['coverage']for q in played]),
        byStatement=stats([q['total']for q in played]),consecutive=stats([q['run']for q in played]),
        busyStatements=sum(q['total']>=.6 for q in played),
        attempts=stats([q['attempts']for q in asked]),allAttempts=sum(q['attempts']for q in asked))
def report(v):
    path=D.parent/('round'+v)
    doc=dict(archive=json.loads((path/'candidate.json').read_bytes())['after_sha256'])
    for group in ['dev','fresh','draw','off']:
        doc[group]=m=describe(v,group)
        print(group,m['n'],m['intended'],m['heard'],m['attacks'],m['consecutive'],m['spanSeconds'],m['playedFraction'],m['allAttempts'])
    save(path/'sections.json',doc)
if __name__=='__main__':report(sys.argv[1])

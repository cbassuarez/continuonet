"""Pair heard three-note breaks, including cases where the player kept its donor rhythm."""
from pathlib import Path
from collections import defaultdict
from statistics import median
import json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'

def read(version):
    root=L/('round'+version)
    rows=[json.loads(s) for s in (root/'regression.jsonl').read_bytes().splitlines()]
    check=json.loads((D.parent/('round'+version)/'regression.json').read_bytes())
    assert len(rows)==len(check['jobs'])==400
    out={}
    for i,(r,job) in enumerate(zip(rows,check['jobs'],strict=True)):
        assert job['midi']==r['midi'] and not r['bad']
        contacts={(h['tick'],h['pitch'],h['end']) for h in r['hands'] if h['track']==2}
        slots=defaultdict(list)
        for e in r['acts']:
            if e['hand']=='R':slots[e['i']].append(e)
        for slot,notes in slots.items():
            if len(notes)!=3 or set(e['kind'] for e in notes)!={'division'}:continue
            assert len(set(e['event'] for e in notes))==1
            keys=tuple(e['m'] for e in notes)
            assert len(set(keys))==3
            assert all((round(e['on']*960),e['m'],round(e['end']*960)) in contacts for e in notes)
            start=notes[0]['on']
            ticks=[round(960*(e['on']-start)) for e in notes]
            a=round(start*960)
            mpb=r['mpb'][notes[0]['event']]
            assert [rate for tick,rate in r['tempo'] if tick<=a][-1]==mpb
            assert not any(a<t<a+ticks[-1] for t,rate in r['tempo'])
            beat=mpb/1e3
            out[i,slot,keys]=tuple(round((u-t)*beat/960,4) for t,u in zip(ticks,ticks[1:]))
    return out

def compare():
    prior=read('058')
    actual=read('059')
    shared=prior.keys() & actual.keys()
    def stats(pairs):
        scores={}
        for key,rows in (('R058',prior),('R059',actual)):
            a=[rows[k] for k in sorted(pairs)]
            scores[key]=dict(median_gap=median(x for pair in a for x in pair),
                             median_span=median(x+y for x,y in a),
                             paired_even=sum(abs(x-y)<2 for x,y in a))
        return dict(scores,count=len(pairs),shorter=sum(sum(actual[k])<sum(prior[k]) for k in pairs))
    report=dict(old=len(prior),new=len(actual),same_grip_order=stats(shared),
                changed=stats({k for k in shared if actual[k]!=prior[k]}))
    print(report)
    (D/'grips.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':compare()

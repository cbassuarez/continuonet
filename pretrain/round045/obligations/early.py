"""Tell the gesture before the chosen preparation what its legal next grip will be."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect45 as c
import pivot45
from trial import run


@contextmanager
def ahead(report):
    import voice15
    from r044 import back44
    native=voice15.Player.prepare
    def prepare(p,k,protect):
        native(p,k,protect)
        before=len(report)
        pivot45.lead_in(p.env,k+1,protect,report)
        if len(report)>before:
            report[-1]['prepared_at']=k
    with patch.object(voice15.Player,'prepare',prepare):yield


def detail41():
    import reader,voice15
    from r044 import back44
    native=voice15.Player.prepare
    events=[]
    def prepare(p,j,protect):
        ctx=back44._active.get()
        due=p.due
        native(p,j,protect)
        if j==11 and ctx and j+1 in ctx[0]:
            e=p.env
            a,b,curr,_=protect(e.sl,e.path)
            events.append(dict(accepted_landing=due,entry=sorted(e.enter[j]),expected=sorted(a[j]),carry=sorted(e.carry[j]),
                preceding_leave=sorted(e.leave[j-1]),expected_leave=sorted(b[j-1]),
                preceding=[e.path[j-1],e.path[j]],gesture=p.log[-2].get('action')))
    with patch.object(voice15.Player,'prepare',prepare):
        p=reader.chains(**c.JOBS[41]['cfg'])
        assert c.verified(p)['midi']==c.CROSS[41]['after']
    return list({json.dumps(x):x for x in events}.values())


if __name__=='__main__':
    old=json.loads((c.D/'inspection.json').read_bytes())
    report=dict(seal=c.enter(),script=c.sha(Path(__file__).read_bytes()),pivot=c.sha(Path(pivot45.__file__).read_bytes()),
                source=c.sha((c.D/'inspection.json').read_bytes()),rows=[],bind=detail41())
    print(report['bind'],flush=True)
    assert old['seal']==report['seal']
    for i in [41,44,47,10,14]:
        first=next(x['source'] for x in old['cases'] if x['index']==i)
        with patch.object(pivot45,'earlier',ahead):row=run(i,first)
        print(i,row['mode'],row['same_clock'],row['same_lower'],row['proposals'][:1],flush=True)
        report['rows'].append(row)
        (c.D/'early.json').write_text(json.dumps(report,indent=1)+'\n')

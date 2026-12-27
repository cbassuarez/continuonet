"""Expose the pre-performance planning boundary in the existing verification, in process only."""
from pathlib import Path
import os,sys,json
from unittest.mock import patch
from collections import Counter
HERE=Path(__file__).resolve().parent
STRESS=HERE.parent/'round034/stress'
sys.path.insert(0,str(STRESS))
import types,runpy
replay=types.SimpleNamespace(**runpy.run_path(str(STRESS/"replay.py")))

PLAYER=HERE.parents[1]/'local/round034/player-8b73aed4d16c'

def contacts(notes,limit):
    return [(a,b,m,h) for a,b,m,h in notes if a<limit or h!=2]
def bound(p,at,steps):
    rows=p['structure']
    i,=[i for i,r in enumerate(rows) if round(960*r['t'])==at]
    j=i
    for _ in range(steps):
        if not j or not rows[j]['local']:break
        j-=1
    return round(960*rows[j]['t']),i-j,not rows[j]['local']

def physical(base,p,cut,at):
    import reader,keyaudit,substitution15
    from r025.anticipate.anticipate25 import commitments
    from r024.physical.physical24 import analyze
    from r022.cadence import policy
    decoded=keyaudit.decode(reader.verified34(p))
    old=keyaudit.decode(reader.verified34(base))
    rows=policy.inspect(p,{r['event']:r['degree'] for r in p['round024']['details']['approaches']
                           if r['family']=='retained-seventh'})
    assert decoded[1:]==old[1:]
    assert keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert not analyze(p,decoded)['summary']['unresolved_exact']
    for k in ('bass','seed','key','registration','expanded','meter','instrument'):
        assert base[k]==p[k]
    def voices(q):return [r for r in q['structure'] if round(960*r['t'])<cut]
    assert voices(base)==voices(p)
    x,y=old[0],decoded[0]
    assert contacts(x,cut)==contacts(y,cut)
    assert commitments(base,cut)==commitments(p,cut)
    sites=[]
    for r in rows:
        if r['family']!='retained-seventh':continue
        assert not r['faults']
        m,=[v['start'] for v in r['lines'] if v['fixed']]
        a,b,_,_=next(n for n in y if n[0]<r['join']<n[1] and n[2:]==(m,2))
        sites.append(dict(slot=r['slot'],join=r['join'],held=[a,b,m],voices=[[u['start'],u['finish']] for u in r['lines']]))
    assert len(sites)==p['round024']['allocation']['slots']//5==2
    oldf,newf=commitments(base,at),commitments(p,at)
    prior={key for key in oldf.keys()&newf.keys() if oldf[key]!=newf[key]}
    return dict(held=sites,earlyChangedFingerRecords=len(prior),
        earlyRemoved=sorted(set(contacts(x,at))-set(contacts(y,at))),
        earlyAdded=sorted(set(contacts(y,at))-set(contacts(x,at))),
        originalPriorContacts=len(contacts(x,at)),removed=len(set(x)-set(y)),added=len(set(y)-set(x)),
        newOmissions=sorted(set(p['round024']['omit'])-set(base['round024']['omit'])))

def test(q,control,steps):
    import reader
    from r028 import ground28
    attempts=[]
    native=ground28.prove
    def check(base,trial,start,omit):
        cut,n,whole=bound(base,start,steps)
        row=dict(cut=cut,steps=n,original=start,whole=whole)
        attempts.append(row)
        try:native(base,trial,cut,omit)
        except Exception as exc:
            row.update(rejected=str(exc))
            raise
        row.update(accepted=True)
    with patch.object(ground28,'prove',check):
        p=reader.chains(**q)
    meta=p['round024']
    log=meta['ground28']
    data=reader.verified34(p)
    result=dict(steps=steps,sha256=replay.hash_bytes(data),attempts=attempts,
                refusals=log['refusals'],selected=log['selected'])
    if log['selected']:
        assert attempts[-1]['accepted']
        r=attempts[-1]
        result.update(physical(control,p,r['cut'],r['original']))
    else:assert reader.verified34(control)==data
    return result

def main():
    inputs=STRESS/'gaps.json'
    assert replay.file(inputs)=='9677e2292ad4b3df0bb48ec7548f7489441f93c69525b29baed24d602d02a83e'
    assert replay.file(HERE/'PLAN.md')=='eb23289078a2e678c9a8142d92747254707332378e8bdab91b48877ed2f4fff4'
    tasks=list(replay.requests())
    pins=replay.setup(PLAYER,tasks)
    assert pins['archive']=='4ee217df1fd48d93955a36c4fb3e89c5826b62b9984e1fa3788879ea41cfe259'
    import reader
    out=[]
    for g in json.loads(inputs.read_bytes())['cases']:
        i=g['index']
        q=tasks[i]['config']
        base=reader.chains(**q)
        assert replay.hash_bytes(reader.verified34(base))==g['midi']
        results=[test(q,base,n) for n in range(4)]
        assert not results[0]['selected']
        first=next((row['steps'] for row in results if row['selected']),None)
        print(i,first,[r['selected'] for r in results],flush=True)
        out.append(dict(index=i,baseline=g['midi'],first=first,results=results))
    report=dict(archive=pins['archive'],gaps=replay.file(inputs),code=replay.file(Path(__file__)),
                plan=replay.file(HERE/'PLAN.md'),cases=out)
    (HERE/'results.json').write_text(json.dumps(report,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()

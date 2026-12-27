"""Post hoc. Exact anchored two-attack pulses and cost of switching the entire R033 study on."""
from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import facts,OUT,HERE,sha,filehash

RAW='8f97d315deb127478d16546ff4b7418582844edade09ac323059a32806498cba'


def starts(profile,meter):
    hits={a for a,b,m in profile['right_body']}
    step=960 if meter=='3/4' else 1440
    goal=480 if meter=='3/4' else 960
    totals=Counter()
    for k in range(0,23040,step):
        ts=sorted(a-k for a in hits if k<=a<k+step)
        if not ts or ts[0]!=0:continue
        totals['anchored']+=1
        if len(ts)==2:
            totals['two']+=1
            if ts[1]==goal:totals['target']+=1
        if len(ts)>2:totals['more']+=1
    return totals


def main():
    raw=(OUT/'records.json').read_bytes()
    assert sha(raw)==RAW
    rows=json.loads(raw)['rows']
    result={}
    for i in range(0,len(rows),4):
        b,n,f,d=rows[i:i+4]
        for label,obs,base,explicit in zip(f['genres'],n['results'],f['results'],d['results'],strict=True):
            q=result.setdefault(label,dict(nominal=Counter(),fixed=Counter(),pulse=Counter(),changed=Counter()))
            p0,_=facts(n,obs)
            p1,m1=facts(f,base)
            p2,m2=facts(d,explicit)
            q['nominal'].update(starts(p0,n['meter']))
            q['fixed'].update(starts(p1,f['meter']))
            q['pulse'].update(starts(p2,d['meter']))
            q['changed'].update({key:int(p1[key]!=p2[key]) for key in ('right_body','first','second','bass','left','positions',
                     'registration','lifts','ornament_sites','heard80','held_at_return','assignments','finish','tempo')})
            q['changed'].update(first_attacks_delta=m2['first']-m1['first'],second_attacks_delta=m2['second']-m1['second'],
                held_delta=m2['held']-m1['held'],complete_delta=m2['complete']-m1['complete'])
    (HERE/'conditions.json').write_text(json.dumps(dict(raw=RAW,method=filehash(Path(__file__)),results=result),indent=1)+'\n')
    for k,v in result.items():print(k,v)


if __name__=='__main__':main()

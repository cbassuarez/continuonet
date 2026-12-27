"""Physical lower bound only on the five unresolved A-flat approaches."""
from pathlib import Path
import sys,json
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readings import *

def bounds():
    init()
    import reader,arrival61 as a
    outputs=[]
    for key,p,err in load('prior'):
        if p['key']!='Cm':continue
        ns,tm,ppq=a.keyaudit.decode(reader.verified24(p))
        clock=a.keyaudit.clock(tm)
        for i in a.join29.sevenths(p,None):
            before,after=a.guard55.coverage(p,i)
            if before>=a.MIN:continue
            s,r=p['structure'][i:i+2]
            assert s['b']==44 and r['b']==43
            rows=deepcopy(p['fingering']['assignments'])
            left,edge=[round(u['t']*ppq) for u in (s,r)]
            grip=[next(w for w in reversed(rows) if w['track']==h and w['pitch']==m and w['tick']<edge and w['end']>left)
                  for h,m in [(0,s['b'])]+[(2,k) for k in s['voicing']]]
            start=max([left]+[k['tick'] for k in grip])
            mpb=p['trajectory'][i]['mpb']
            stop=start+(a.MIN+mpb-1)//mpb
            assert stop<edge
            changes=[]
            for k in grip:
                if k['end']>=stop:continue
                changes.append(dict(midi=k['pitch'],hand=k['hand'],carried=k['tick']<left,
                                    extra_ms=round((clock(stop)-clock(k['end']))/a.MS,4)))
                k['end']=stop
            trial=sorted((k['tick'],k['end'],k['pitch'],k['track']) for k in rows)
            safe=a.keyaudit.scan(trial,tm,ppq)['passed']
            hands=a.substitution15.verify(trial,tm,ppq,rows) if safe else False
            hypothetical=deepcopy(p)
            hypothetical['fingering']['assignments']=rows
            target=a.guard55.coverage(hypothetical,i)[0]
            assert target>=a.MIN and not list(a.proposals(p,i,clock))
            outputs.append(dict(index=int(key),slot=i,changes=changes,
                former_ms=round(before/a.MS,4),possible_ms=round(target/a.MS,4),
                remaining_ms=round((clock(edge)-clock(stop))/a.MS,4),
                key_reset=safe,fingers=hands))
    assert [x['index'] for x in outputs]==[0,60,61,62,63]
    return dict(archive=SEAL,scope='Assignment copies only',results=outputs)
if __name__=='__main__':
    trial=bounds()
    path=D/'limits.json'
    if path.exists():assert get(path)==trial
    else:path.write_text(json.dumps(trial,indent=1)+'\n')
    print(json.dumps(trial,indent=1))

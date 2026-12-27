"""Full off-profile requests, with every incumbent MIDI and fingering held fixed."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,os,sys
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'round033'
sys.path.insert(0,str(BASE/'behavior'))
import stock

def test(model):
    sys.path.insert(0,str(model))
    os.chdir(model)
    import reader,mr09,keyaudit,substitution15
    from r034.commit34 import promises
    arm=dict(close07=dict(result='played',keys=[72,74,72],onsets=[10,20,30],end=40),
        clausula09=dict(held_at_start=[[2,34,69],[8,60,67]],boundary=40,
                        extension=[[20,28,74,'R','close07',0],[30,40,72,'R','close07',1]]))
    assert promises([arm])=={(30,72):40,(2,69):34,(8,67):40,(20,74):28}
    assert promises([dict(arm,close07=dict(result='declined')),{}])=={}
    assert promises([arm,dict(close07=dict(result='played',keys=[69],onsets=[2],end=39))])[2,69]==39
    assert reader.chains is reader.round034 is reader.round033 and reader.verified34 is reader.verified33
    source=stock.OUT/'stock.jsonl'
    prior=json.loads((BASE/'releases-646faf48671a.json').read_bytes())
    assert prior['controls']==sha256(source.read_bytes()).hexdigest()
    rows=list(map(json.loads,source.read_text().splitlines()))
    assert len(rows)==208 and [r['cfg'] for r in rows]==list(stock.jobs())
    summary=Counter()
    changed=[]
    for i,row in enumerate(rows):
        q=row['cfg']
        try:p=reader.chains(**q)
        except reader.NoReading as exc:
            summary['refused' if 'decline' in row else 'lost']+=1
            changed.append(dict(id=i,config=q,error=str(exc)[-400:]))
            continue
        data=reader.verified34(p)
        decoded=keyaudit.decode(data)
        assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
        assert mr09.verify(p,decoded)==p['mr09']['joined']
        digest=sha256(data).hexdigest()
        fingers=stock.digest(p['fingering']['assignments'])
        if digest==row.get('midi') and fingers==row['assignment']:
            summary['same']+=1
            continue
        summary['recovered' if 'decline' in row else 'different']+=1
        changed.append(dict(id=i,config=q,midi=digest,prior=row.get('midi'),fingers=fingers,
               key_count=len(decoded[0]),signs=p['mr09']['signs'],joins=len(p['mr09']['joined']),
               retries=len(p['fingering']['retries'])))
    report=dict(player=model.name,archive=sha256(model.with_suffix('.zip').read_bytes()).hexdigest(),
                source=prior['controls'],counts=summary,cases=changed)
    (HERE/'ordinary.json').write_text(json.dumps(report,indent=1)+'\n')
    print(summary,flush=True)
    assert summary['same']==196 and summary['recovered']==12
if __name__=='__main__':test(Path(sys.argv[1]).resolve())

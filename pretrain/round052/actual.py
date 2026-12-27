"""Measure natural delivery, intact controls and replay of all changed regression cases."""
from pathlib import Path
import json,sys,os
from hashlib import sha256
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from screen import prompts,classify
def load(f):return json.loads((D/(f+'.json')).read_bytes())

def compare(p,q):
    import reader,keyaudit,substitution15
    from r042 import memory42
    from r024.strokes import strokes24
    from r024.ledger24 import canonical
    from r052 import roll52
    log=q['strokes24']
    assert log['automatic52'] and log['mode']=='rise' and log['applied']
    assert log['reference']==p['round024']['sha256']!=log['sha256']
    j=log['change']['event']
    start,end=[round(t*960) for m,t,*rest in q['bass'][j:j+2]]
    assert strokes24.verify(q)==reader.verified52(q)
    def audit(piece):
        raw=keyaudit.decode(reader.verified52(piece))
        rows=piece['fingering']['assignments']
        assert substitution15.verify(*raw,rows) and keyaudit.scan(*raw)['passed']
        assert roll52.first(piece,raw)==j
        group=sorted((r['tick'],r['pitch']) for r in rows if r['track']==2 and start<=r['tick']<end)
        assert len(group)==3 and group==sorted(group,key=lambda v:v[1])
        masked=sorted(canonical(dict(v,tick=0)) if v['track']==2 and (v['tick'],v['pitch']) in group[1:]
                      else canonical(v) for v in rows)
        return group,dict(fingers=masked,clock=raw[1:],history=memory42.observations(piece,raw),
                locked=[piece.get(k) for k in ('registration','bass','key','structure','cadential','seed','length','plans')])
    a,b=audit(p)
    c,d=audit(q)
    assert b==d and a[0]==c[0] and a!=c
    return dict(event=j,source=log['reference'],target=log['sha256'],old=a,new=c,cell=log['change']['observed']['law']['cell'])

def main(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    outcomes={x['id']:x for x in load('cells')}
    measured=[]
    for base,(name,cfg) in zip(load('screen'),prompts(),strict=True):
        assert name==base['id']
        q=reader.chains(**cfg)
        raw=reader.verified52(q)
        predicted=False
        if name in outcomes:
            row=outcomes[name]
            c=row['cells'][row['selected']]
            predicted='gaps' in c and not c['changed']
        active='strokes24' in q and q['strokes24'].get('automatic52')
        assert bool(active)==predicted,(name,predicted,active)
        if active:
            p=reader.chains(**dict(cfg,stroke={'mode':'off'}))
            check=compare(p,q)
            assert base['sha']==check['source'] and check['cell']==row['selected']
            assert q['strokes24']['change']['observed']['gaps_ms']==c['gaps']
            measured.append(dict(id=name,**check))
        else:assert sha256(raw).hexdigest()==base['sha']
    reg=[]
    for item in load('checks')['timing']:
        cfg=item['request']
        p=reader.chains(**dict(cfg,stroke={'mode':'off'}))
        q=reader.chains(**cfg)
        check=compare(p,q)
        assert (item['before'],item['after'])==(check['source'],check['target'])
        reg.append(dict(group=item['group'],index=item['index'],**check))
    summary=dict(archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),total=len(load('screen')),
                 measured=measured,regression=reg)
    (D/'actual.json').write_text(json.dumps(summary,indent=1)+'\n')
    print(len(measured),len(reg))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())

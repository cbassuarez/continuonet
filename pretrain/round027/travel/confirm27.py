"""One paired proposal per first complete written return. Fresh panel in the lock."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import *
from cost import opened,OPEN
import breath27,wait27,figures

TEST=(
   ('turn_down','C','2/4','C3 A2 | F2 G2 | E2:6 D2','G2*2 C3*2'),
   ('delayed','G','2/4','G3 D3 | B2 C3 | D3 A2','D3*2 G2*2'),
   ('low_sixth','F','2/4','F2 G2 | Bb2 C3 | D3 G2:6','C3*2 F3*2'),
   ('late_bass','Dm','2/4','D3 Bb2 | G2 A2 | C3 E3','A2:#*2 D3*2'),
   ('rising','C','3/4','C3*2 E3 | A3 D3*2 | F3*2 D3','G2*3 C3*3'),
   ('second_inversion','D','3/4','D3 A2*2 | G2 F#2:6*2 | A2:64*2 E3','A2*3 D3*3'),
   ('dropped','F','3/4','F3*2 E3:6 | C3 Bb2*2 | D3*2 G2','C3*3 F3*3'),
   ('brief','Bm','3/4','B2 A2*2 | D3 E3*2 | D3 C#3:6*2','F#2:#*3 B2*3'),
   ('up','Am','6/8','A2*1.5 D3*1.5 | F3*1.5 E3*1.5 | D3*1.5 B2*1.5','E2:#*3 A2*3'),
   ('circle','D','6/8','D3*1.5 G2*1.5 | E2*1.5 A2*1.5 | G2*1.5 E3*1.5','A2*3 D3*3'),
   ('over','C','6/8','C3*1.5 G3*1.5 | A3*1.5 F3*1.5 | G2*1.5 D2*1.5','G2*3 C3*3'),
   ('minor','Em','6/8','E2*1.5 G2*1.5 | B2*1.5 D3*1.5 | G3*1.5 F#3:6*1.5','B2:#*3 E3*3'),
   ('landing','C','4/4','C3*2 E3 F3 | C3*2 B2:6 D3','G2*4 C3*4'),
   ('upper','G','4/4','G3*2 E3 C3 | A2*2 D3 A3','D3*4 G3*4'),
   ('lower','F','4/4','F2 A2*2 Bb2 | C3*2 D3 G2','C3*4 F3*4'),
   ('pickup','Dm','4/4','D3 G2*2 Bb2 | A2*2 F2 E2:6','A2:#*4 D3*4'),
)


def contour(desc):
    name,key,meter,text,finish=desc
    n,d=map(int,meter.split('/'))
    pitches=[s.b for s in figures.read(text,key,n*4/d)['slots']]
    return tuple(m-pitches[0] for m in pitches)


def fresh():
    earlier=set(map(contour,OPEN+DEV))
    assert len(set(map(contour,TEST))-earlier)==16
    for j,(name,key,meter,text,finish) in enumerate(TEST):
        for k in range(4):
            yield dict(name=name,cfg=dict(text=text,key=key,meter=meter,finish=finish,passes=2,
                 seed=27301+4*j+k,school=('continuo','diruta','couperin','santamaria')[k],
                 bpm=(88,105,78,100)[k],instrument=('organ','harpsichord')[(j+k//2)%2],
                 florid=(0,.25,.5,0)[k],timing='micro'))


def controls():
    closed=list(requests())
    for i in [0,6,10,16]:
        yield closed[i]
    for name,options in [
       ('short312',dict(text='E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',key='Bm',meter='3/4')),
       ('held',dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',key='Cm',meter='4/4')),
       ('suspension',dict(text='C3*2 F2:6*2 | G2:4-3*2 D3*2',meter='4/4',key='C',passes=2,finish='C3*4')),
       ('end',dict(text='F2 A2 | B2:6 D3 | G2*2 | C3*2',key='C',meter='2/4'))]:
        yield dict(name=name,cfg=dict(options,seed=71102,timing='micro',bpm=80))


def freeze():
    check()
    files=['wait27.py','reassign.py','breath27.py','weights.json','observe.py','cost.py','confirm27.py',
           'PLAN.md','MECHANICAL.md','CONFIRM.md']
    return dict(player=PIN,files={k:digest(HERE/k) for k in files},
              pilot=[s for s in opened() if s['cfg']['seed'] in (27101,27106,27108,27109)],
              controls=list(controls()),fresh=list(fresh()))


def masked(base,event):
    cut=base['bass'][event][1]
    history=[]
    for n in base['actions']:
        if n['on']<cut:
            history.append(dict(n,end=min(cut,n['end'])))
    p=dict(base,trajectory=base['trajectory'][:event],actions=history)
    expected=breath27.predict(base,event)
    assert breath27.predict(p,event)==expected
    return None if expected is None else expected['occupied']


def evaluate(spec):
    cfg=spec['cfg']
    r=dict(name=spec['name'],seed=cfg['seed'],meter=cfg['meter'],instrument=cfg.get('instrument'))
    old=binds26.plan
    previous=play.perform,keybed.Bed.commit
    def trial(p,packet,respond):
        base=old(p,packet,respond)
        initial=ledger24.fingerprint(base)
        event=wait27.first_return(base)
        if event:
            r['forecast']=masked(base,event)
        raw=legacy06.encode(base)
        r['original']=sha256(raw).hexdigest()
        assert r['original']==base['round022']['sha256']
        lg=[]
        target=wait27.plan(base,packet,respond,report=lg)
        assert initial==ledger24.fingerprint(base)
        r['changed']=target is not base
        r['report']=lg
        if r['changed']:
            assert lg[0]['selected']
            data=legacy06.encode(target)
            notes,tempo,q=keyaudit.decode(raw)
            after,new_t,res=keyaudit.decode(data)
            assert tempo==new_t and q==res==960
            cut=lg[0]['cut']
            end=round(base['bass'][event+1][1]*q)
            change=lg[0]['shift_ticks']
            def translate(x):
                a,b,m,h=x
                if h==2 and cut<=a<end:
                    return a+change,b,m,h
                return x
            assert sorted(map(translate,notes))==after and notes!=after
            def assignment(n):
                a=n['tick']
                if n['track']==2 and cut<=a<end:
                    return dict(n,tick=a+change)
                return n
            key=lambda n:(n['tick'],n['end'],n['pitch'],n['track'])
            assert sorted(map(assignment,base['fingering']['assignments']),key=key)==sorted(target['fingering']['assignments'],key=key)
            assert base['bass']==target['bass'] and base['structure']==target['structure']
            assert base['registration']==target['registration']
            r.update(time=round(keyaudit.clock(tempo)(cut)/(q*1e6),6),
                     contacts=len(notes),left=sum(h!=2 for a,b,m,h in notes),transfers=sum(
                         'transfer'in n for n in target['fingering']['assignments']))
            for v in (raw,data):
                (OUT/(sha256(v).hexdigest()+'.mid')).write_bytes(v)
        return target
    try:
        with patch.object(binds26,'plan',trial):
            p=reader.round026(**cfg)
    except reader.NoReading as ex:
        r['declined']=[s['stage'] for s in ex.args[1]]
        r['new_decline']='original'in r
        return r
    finally:
        assert previous==(play.perform,keybed.Bed.commit) and old==binds26.plan
    ledger=reader.performance(p)
    r['result']=ledger['midi']
    assert not ledger['summary']['physical']['unresolved_exact']
    if r['changed']:
        log=r['report'][0]
        assert ledger['joins'][log['event']-1]['R']['breath']
    else:
        assert r['result']==r['original']
    return r


def run(part):
    path=HERE/'confirmed.json'
    body=json.loads(path.read_bytes())
    assert body==freeze()
    output=[]
    for s in body[part]:
        try:
            result=evaluate(s)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            result=dict(name=s['name'],error=type(exc).__name__,detail=str(exc)[:160])
        output.append(result)
        if len(output)%16==0:
            print(part,len(output),sum(r.get('changed',False) for r in output),flush=True)
    assert body==freeze()
    counts=dict(requests=len(output),played=sum('result'in r for r in output),
        eligible=sum(bool(r.get('report')) for r in output),
        errors=sum('error'in r for r in output),new_declines=sum(r.get('new_decline',False) for r in output),
        changed=sum(r.get('changed',False) for r in output),
        reasons=Counter(l['reason'] for r in output for l in r.get('report',[]) if not l['selected']))
    print(part,counts)
    save(HERE/(part+'.json'),dict(lock=digest(path),counts=counts,rows=output))


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        save(HERE/'confirmed.json',freeze())
    else:
        run(sys.argv[1])

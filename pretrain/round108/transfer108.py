"""Evaluate locked weights on earlier sheets, reserved performances and prior reader output."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from precision108 import *
from fit101 import simple,prior
sys.path.insert(0,str(D.parent/'round100'))
def load_candidate():
    report1=load(D/'precision.json')
    assert report1['selection']==digest(D/'choice.json')and report1['code']==digest(D/'precision108.py')
    winner=report1['winner']
    path=L/(winner+'.json')
    assert digest(path)==report1['checks'][winner]['pin']
    q=restore(load(path))
    return path,q
def study():
    from hear100 import panel
    raw,_=corpus()
    base,reference=choice()
    source,candidate=load_candidate()
    old=load(F/'transfer.json')
    learned=transfer.find(old['winner'],Examples(streams(raw,TRAIN)))
    weights0=dict(full=reference,compressed=candidate,printed=prior(),performed=learned)
    sets=panels(raw,reserve=True)
    checks={}
    for ms in (35,60,90):
        sets['player'+str(ms)]=Examples(panel(ms=ms)[0])
        if ms!=60:sets['test'+str(ms)]=Examples(streams(raw,[5],spread=ms))
    from quality98 import empirical
    for name,d in sets.items():
        scores={k:predict(p,d)for k,p in weights0.items()}
        scores['reset']=predict(candidate,d,'zero')
        if name in ('earlier','test'):
            for ctl in ('displace','shuffle'):
                x=examples('check',ctl)if name=='earlier'else Examples(streams(raw,[5]),ctl)
                scores[ctl]=predict(candidate,x)
        if name in ('earlier','test')or name.startswith('player'):
            chance=empirical(examples('fit'))if name=='earlier'else simple(Examples(streams(raw,TRAIN)))
            scores['empirical']=np.broadcast_to(chance,d.y.shape)
        checks[name]=dict(n=len(d.x),groups=len(set(d.group)),scores={k:evaluate(d,x)for k,x in scores.items()},
            changes=delta(scores['full'],scores['compressed']))
        if name=='earlier':
            checks['strict']=dict(n=int(d.strict.sum()),scores={k:report(d,x,d.strict)['macro']for k,x in scores.items()})
        print(name,len(d.x),{k:round(z['all']['macro']['loss'],4) for k,z in checks[name]['scores'].items()},flush=True)
    def ok(k,r):
        a=checks[k]['scores']
        score=lambda z:a[z]['all']['macro']['loss']
        return score('compressed')<score('empirical') and score('compressed')<=score(r)+.25
    permitted=ok('earlier','printed')and ok('test','performed')
    result=dict(script=digest(Path(__file__)),selection=digest(D/'precision.json'),payload=digest(source),
            check=checks,permitted=permitted)
    export(D/'transfer.json',result)
    if permitted:(D/'pulse108.json').write_bytes(source.read_bytes())
    print('admit',permitted)
if __name__=='__main__':study()

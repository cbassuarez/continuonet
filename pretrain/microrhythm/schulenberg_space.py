"""Bounded private change at one decision. No modification to any engine files."""
import math,sys
from schulenberg_free import (OUT,read,save,perform,priority_runtime,grips04,assess10,
                               validate,digest,traceback,record,keyaudit)

original=priority_runtime.adjust
MELODIC={'print','practice','trill','turn','upper','lower'}


def heard(line):
    # Read only earlier events already accepted by the hand. Some shakes are
    # embedded in the base accompaniment and show up only after it is heard.
    return (line.get('heard20',{}).get('activity')==2 or 'grip04' in line or
            line.get('type') in MELODIC and line.get('family')!='plain')


def adjust(mode):
    def apply(player,i,head,z):
        changed,detail=original(player,i,head,z)
        if not detail or head!=1:return changed,detail
        s=player.env.sl[i]
        best=max(row['delta'] for row in detail['scores'])
        prior=[v['slot'] for v in player.log[:-1] if v['slot']<i and heard(v)]
        last=prior[-1] if prior else None
        gap=None if last is None else s.t-player.env.sl[last].t
        space=gap is None or gap>player.env.meter
        previous=detail['tilt'][2]
        if mode=='floor':offset=max(0.,previous)
        elif mode=='free':
            shape=max(0.,previous,.80*math.tanh(best/1.5))
            offset=shape+(.55+.20*bool(s.beat) if space else 0.)
        else:raise ValueError(mode)
        assert 0.<=offset<=1.55 and offset>=previous
        detail.update(previous=previous,tilt=[0.,0.,offset],last=last,space=space,
                      position=s.beat,mode=mode,winning_line=best)
        return [z[0],z[1],z[2]+offset],detail
    return apply


def run(uid,mode):
    folder=OUT/uid
    prior=read(folder/'selected.json')
    first=folder/str(prior['seed'])
    setup=read(first/'audit.json')
    config=setup['config']
    path=folder/mode
    path.mkdir(exist_ok=False)
    priority_runtime.enabled=mode!='off'
    priority_runtime.style=setup['style']
    priority_runtime.trace=[]
    priority_runtime.adjust=adjust(mode) if mode in ('free','floor') else original
    log=dict(config=config,style=priority_runtime.style,passed=False,mode=mode)
    try:
        p=grips04.perform(**config)
        save(path/'performance.json',p)
        data=assess10.encode(p)
        (path/'piece.mid').write_bytes(data)
        log['midi']=digest(data)
        log['same_as_earlier']=digest(data)==prior['sha256']
        log['seconds']=record.clock(p)[1](p['length'])+1.8
        validate(uid,p,(path/'piece.mid').read_bytes(),log)
        log['passed']=True
    except Exception:
        log['error']=traceback.format_exc()
    finally:
        priority_runtime.adjust=original
    log['attempted_decisions']=len(priority_runtime.trace)
    save(path/'audit.json',log)
    print(uid,mode,log['passed'],'unchanged' if log.get('same_as_earlier') else 'changed',
          log.get('routes'),log.get('error','')[-125:],flush=True)


if __name__=='__main__':
    for mode in sys.argv[1:] or ['free','off','floor']:
        for uid in ('45','38','44','36','51c','312'):
            run(uid,mode)

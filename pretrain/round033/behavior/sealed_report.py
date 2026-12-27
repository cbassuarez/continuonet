"""Sealed report and a deliberately selected quantizer boundary outside the main cases."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sealed as a
from stock import OUT,HERE,serial


def paired(x,y):
    out=Counter(attempted=1)
    if not ('midi' in x and 'midi' in y):
        return out
    out['verified']=1
    for k in ('midi','notes','left','right','clock','onsets','pitch_release','fingers',
              'masked','verification','mask_contacts','guard_contacts'):
        out[k]+=int(x[k]!=y[k])
    return out


def aggregate(rows):
    out=Counter(requests=len(rows))
    for r in rows:
        if 'midi' not in r:
            out['failure' if 'failure' in r else 'decline']+=1
            continue
        out['verified']+=1
        out['hidden_slots']+=len(r['masked'])
        out['protected_slots']+=len(r['protected'])
        out['with_offer']+=int(bool(r['details']))
        for d in r['details']:
            out['logged']+=1
            for k in ('long','triple','masked','protected','changed'):
                out[k]+=int(d[k])
            out['unconfirmed']+=int(not (d['forecast'] and d['same']))
            out['phase'+str(d['phase'])]+=1
    return out


def states(meter):
    from r033 import music33,pulse33
    from statistics import mean
    # Equal weighting is solely a sensitivity check. A missing past is possible
    # at position zero, never later in the bar for this continuous schedule.
    full,compact=[music33.weights()[pulse33.family(meter)][tag] for tag in ('full','i8')]
    shift=[]
    change=[]
    for c in pulse33.family(meter):
        for j in range(pulse33.PULSES[meter]):
            for past in range(-1 if j==0 else 0,4):
                p,q=pulse33.predict(full,meter,j,past,c)
                r,s=pulse33.predict(compact,meter,j,past,c)
                same_phase=same_third=0.
                for k in range(4):
                    # Intersection of same-phase uniform intervals, then
                    # condition on the same independent third-contact draw.
                    mass=max(0.,min(sum(p[:k+1]),sum(r[:k+1]))-max(sum(p[:k]),sum(r[:k])))
                    same_phase+=mass
                    same_third+=mass*(1.-abs(q[k]-s[k]))
                shift.append(1.-same_phase)
                change.append(1.-same_third)
    return dict(states=len(shift),mean_phase=mean(shift),max_phase=max(shift),
                mean_joint=mean(change),max_joint=max(change))


def stress():
    import numpy as np,reader
    from r033 import music33,pulse33
    table=music33.weights()['CP']
    p,r=[pulse33.predict(table[key],'3/4',0,-1,'C')[0] for key in ('full','i8')]
    for seed in range(33204,43204):
        u=np.random.default_rng([seed,0,33033]).random()
        f,g=[sum(u>=sum(z[:k]) for k in (1,2,3)) for z in (p,r)]
        if f!=g:
            break
    else:
        return None
    name,first=next(a.cases())
    rows=[]
    for mode in ('dance','dance8'):
        cfg=dict(first,seed=seed,style='chaconne',upper=mode)
        try:
            p0=reader.chains(**cfg)
            result=a.audit(name,cfg,p0)
            contact=p0['voicelines'][0].get('pulse33',{}).get('proposed')
            if contact:
                result['initial_ticks']=[n[0] for n in contact]
        except reader.NoReading as error:
            result=dict(decline=[e.get('stage') for e in error.args[1]])
        rows.append(result)
    return dict(seed=seed,draw=u,float_phase=f,byte_phase=g,
                gate=[r.get('initial_ticks') for r in rows],
                result=paired(*rows),observed=[r.get('verification',r.get('decline')) for r in rows])


def main():
    pin=a.start()
    rows=[json.loads(line) for line in (OUT/(a.TAG+'.jsonl')).read_text().splitlines()]
    report=dict(checkpoint=pin,requests=aggregate(rows),quantization=Counter(),pulse_sham=Counter(),
                off_neutral=Counter(),families={},schools={},active={},margins={},conditions={})
    for sig in a.GRIDS:
        report['margins'][sig]=states(sig)
    for name in ('grid','light','off','fourth','major','minor'):
        report['conditions'][name]=aggregate([r for r in rows if r['name']==name])
    for mode in a.MODELS:
        report['active'][mode]=aggregate([r for r in rows if r['cfg'].get('upper')==mode])
    for j,(name,cfg) in enumerate(a.cases()):
        block=[r for r in rows if r['j']==j]
        assert len(block)==6+(name=='off')
        for k,v in cfg.items():
            assert all(r['cfg'][k]==v for r in block)
        if name=='off':
            for r in block[:6]:
                report['off_neutral'].update(paired(r,block[6]))
        for x,y in zip(block[:2],block[2:4],strict=True):
            assert x['cfg']['style']==y['cfg']['style']
            report['quantization'].update(paired(x,y))
        compare=paired(block[4],block[5])
        report['pulse_sham'].update(compare)
        if compare['verified']:
            assert block[4]['details']==block[5]['details']
        pair=paired(*block[:2])
        report['families'].setdefault(name+' '+cfg['meter'],Counter()).update(pair)
        if name=='grid':
            school=cfg['school'] if cfg['instrument']=='harpsichord' else 'organ'
            report['schools'].setdefault(school,Counter()).update(pair)
    report['stress']=stress()
    if a.TAG=='sealed' and (OUT/'before.jsonl').exists():
        previous=[json.loads(line) for line in (OUT/'before.jsonl').read_text().splitlines()]
        pairs=list(zip(previous,rows,strict=True))
        assert all(x['cfg']==y['cfg'] for x,y in pairs)
        report['repair']=dict(changed_logs=sum(x!=y for x,y in pairs),changes=Counter())
        for x,y in pairs:
            report['repair']['changes'].update(paired(x,y))
    (HERE/(a.TAG+'.json')).write_text(serial(report,1)+'\n')
    print(serial({k:report[k] for k in ('requests','pulse_sham','off_neutral','quantization','stress','margins')}))


if __name__=='__main__':
    main()

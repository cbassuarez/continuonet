"""Replay both previous-fitted composer folds and score only external aggregate cells."""
from collections import Counter
from hashlib import sha256
import gzip,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from keyboard import OUT,PARENT,FROZEN
sys.path.insert(0,str(PARENT))
import learn,pulse33

MODES=('meter','history','title','full','shuffle')


def ingest():
    report=learn.read(PARENT/'results.json')
    for key,path in (('inventory','inventory.json'),('code','learn.py'),('runtime','pulse33.py'),('weights','pulse33.json')):
        assert report[key]==learn.digest(PARENT/path)
    assert report['inventory']==FROZEN
    assert report['weights']=='31643d069bd179cf21234de29fab8d7e5758ffaabf09d0fd92feb4aa057a43dc'
    assert learn.train.__module__=='learn' and pulse33.predict is learn.predict
    inventory=learn.read(PARENT/'inventory.json')
    for line in (PARENT/'inputs.sha256').read_text().splitlines():
        v,path=line.split('  ')
        assert learn.digest(PARENT.parents[1]/path)==v
    assert inventory['pins']==learn.digest(PARENT/'inputs.sha256') and inventory['code']==learn.digest(PARENT/'collect.py')
    raw=gzip.decompress((learn.LOCAL/'pulses.json.gz').read_bytes())
    assert sha256(raw).hexdigest()==inventory['sha256']
    pulses=json.loads(raw)
    learn.meta=inventory['works'].copy()
    assert pulses.keys()==learn.meta.keys()
    return pulses,report


def prepared(k,v,unique):
    selected=[]
    for *r,n in v['cells']:
        assert n>0 and r[0]==v['meter'] and pulse33.family(r[0])=='SG'
        if not unique or r[-1]:
            selected.extend([r]*n)
    assert len(selected)==v['unique'if unique else 'pulses']
    learn.meta[k]=dict(label='S',partition='additional',composer=v['composer'])
    learn.rows[k]=selected
    return selected


def support(target,train):
    result={}
    for sign in 'SG':
        works=[k for k in train if learn.meta[k]['label']==sign]
        related=[k for k in works if any(r[0]==target[0][0]for r in learn.rows[k])]
        cells={tuple(r[:3]) for k in related for r in learn.rows[k]}
        result[sign]=dict(works=len(works),composers=len({learn.meta[k]['composer']for k in works}),
              meter_works=len(related),meter_composers=len({learn.meta[k]['composer']for k in related}),
              context_matches=sum(tuple(r[:3])in cells for r in target))
    return result


def assess(target,model):
    # Independent full and opposite title decoding through the frozen portable runtime.
    columns={k:[0.]*4 for k in ('history','full','swap','i8')}
    third={k:0. for k in columns}
    changed=0
    for sig,j,past,y,z,_ in target:
        tops=[]
        for arm,p in columns.items():
            key='full'if arm=='swap'else arm
            u,v=pulse33.predict(model[key],sig,j,past,'G'if arm=='swap'else 'S')
            assert abs(sum(u)-1)<1e-12 and len(v)==4 and v[0]==0
            for i in range(4):
                p[i]+=u[i]/len(target)
            third[arm]+=sum(a*b for a,b in zip(u,v,strict=True))/len(target)
            if key=='full':
                tops.append(u.index(max(u)))
        changed+=tops[0]!=tops[1]
    return dict(probabilities=columns,third_unconditional=third,title_top_changes=changed)


def evaluate():
    pulses,prior=ingest()
    ext=learn.read(OUT/'external.json')
    assert {v['id']for v in ext.values()}.isdisjoint(pulses)
    result=dict(frozen={k:prior[k]for k in ('code','runtime','inventory','weights')},
        external_sha256=learn.digest(OUT/'external.json'),
        inventory={k:{n:w for n,w in v.items()if n!='cells'}for k,v in ext.items()})
    for mode in ('all','distinct'):
        distinct=mode=='distinct'
        learn.rows={k:[r for r in v if pulse33.family(r[0])=='SG'and (not distinct or r[-1])]
                    for k,v in pulses.items()if learn.meta[k]['label']in ('S','G')}
        keys=[k for k in learn.rows if learn.rows[k] and learn.meta[k]['partition']=='fit']
        out=result[mode]=dict(folds={},works={})
        for who in ('bach','handel'):
            train=[k for k in keys if learn.meta[k]['composer']!=who]
            check=sorted(set(keys)-set(train))
            assert train and check and all(learn.meta[k]['composer']!=who for k in train)
            models={kind:learn.train(train,kind) for kind in MODES}
            models['i8']=learn.i8(models['full'])
            # Check every score of every earlier work by this composer to
            # establish that this is exactly the original composer fold.
            errors=[]
            for k in check:
                ref=prior['SG'][mode]['works'][k]
                observed=learn.evaluate(k,models)
                assert ref.keys()==observed.keys()
                errors.extend(abs(value-observed[arm][name]) for arm,row in ref.items() for name,value in row.items())
            assert max(errors)<1e-10,max(errors)
            out['folds'][who]=dict(train=train,excluded=check,max_replay_error=max(errors))
            for k,v in ext.items():
                if v['composer']!=who:continue
                target=prepared(k,v,distinct)
                counts=Counter(r[3] for r in target)
                out['works'][k]=dict(eligible=len(target),outcomes=[counts[i]for i in range(4)],
                    third=sum(r[4]for r in target),support=support(target,train),
                    scores=learn.evaluate(k,models),decoded=assess(target,models))
        out['equal_primary']=learn.average([out['works'][k]['scores']for k in ('bach','handel')])
    return result


if __name__=='__main__':
    assert __debug__
    print(json.dumps(evaluate(),sort_keys=True,indent=1,allow_nan=False))

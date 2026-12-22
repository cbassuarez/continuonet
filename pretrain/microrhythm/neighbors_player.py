"""Install the side predictor in a private R008 + MR01 engine. Replay at the actual proposal."""
from pathlib import Path
import json, shutil, sys, os, subprocess, traceback
from hashlib import sha256

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'local/rhythm'
OUT=BASE/'micro-03'
ENGINE=OUT/'player'


def build():
    assert not (OUT/'review').exists()
    if ENGINE.exists():
        raise ValueError('Keep previous players intact')
    parent=BASE/'micro-01/engine'
    assert not any(p.is_symlink() for p in parent.rglob('*'))
    shutil.copytree(parent,ENGINE,ignore=shutil.ignore_patterns('__pycache__'))
    for p in [HERE/'neighbors.py',OUT/'neighbors.json']:
        shutil.copyfile(p,ENGINE/p.name)
    path=ENGINE/'voice20.py'
    a=path.read_text()
    old='''                sign=math.log(.65 if u>0 else .35)'''
    new='''                import neighbor_mode
                prior=neighbor_mode.side(self,i,r,valid,dest)
                sign=math.log(prior if u>0 else 1-prior)'''
    assert a.count(old)==1
    path.write_text(a.replace(old,new))
    (ENGINE/'neighbor_mode.py').write_text('''"""Enable once per process, before play.perform or reader.chains."""
from functools import lru_cache
import neighbors
enabled=False
load=lru_cache(1)(neighbors.read)
def side(player,i,r,valid,dest):
    if not enabled or player.school!='continuo':return .65
    return neighbors.adjust(load(),player,i,r,valid,dest)
''')


def cases():
    prompt=json.loads((BASE.parents[1]/'local/work/v20/inputs/sixths19.json').read_text())
    yield 'single',dict(text='C3:53*4',key='C',meter=4,bpm=80,seed=122201)
    for seed in range(122201,122205):
        yield 'short-'+str(seed),dict(text='6 6 6 6 6 53',bass='G3 F3 E3 D3 C3 G2',key='G',meter=4,bpm=78,seed=seed)
    for seed in [19,122201,122202]:
        yield 'sixths-'+str(seed),dict(prompt,seed=seed)
    yield 'named',dict(prompt,seed=19,rh_options={'school':'couperin'})


def run(arm):
    sys.path.insert(0,str(ENGINE))
    os.chdir(ENGINE)
    import adapter,play,assess10,substitution15,sound19,keyaudit,neighbor_mode
    adapter.ARM='ornaments'
    neighbor_mode.enabled=arm=='context'
    path=OUT/'live'/arm
    path.mkdir(parents=True,exist_ok=True)
    stats={}
    original=neighbor_mode.side
    trace=[]
    def watch(player,i,r,valid,dest):
        u=original(player,i,r,valid,dest)
        if 1 in valid and -1 in valid:
            value=[i,r,valid[0],dest,list(getattr(player,'lastKeys',None) or []),u]
            if not trace or trace[-1]!=value:trace.append(value)
        return u
    neighbor_mode.side=watch
    for label,prompt in cases():
        trace.clear()
        res=stats[label]=dict(config=prompt,passed=False)
        try:
            p=play.perform(**prompt)
            mid=assess10.encode(p)
            (path/(label+'.mid')).write_bytes(mid)
            (path/(label+'.json')).write_text(json.dumps(p,default=lambda x:x.tolist()))
            res.update(digest=sha256(mid).hexdigest(),notes=len(p['actions']),proposals=trace.copy())
            res['checks']=checks=dict(assess10.validate(mid,p))
            assert not any(checks.get(k,0) for k in ['hard','missing','cadential_gaps'])
            assert substitution15.verify(*keyaudit.decode(mid),p['fingering']['assignments'])
            if label.startswith('sixths') or label=='named':
                res['sixths']=sound19.inspect(*[keyaudit.decode(mid)[j] for j in (0,2)])['alerts']
            res['passed']=True
        except Exception:
            res['failure']=traceback.format_exc()[-850:]
        print(arm,label,res['passed'],res.get('sixths',''),res.get('failure','')[-190:],flush=True)
        (path/'results.json').write_text(json.dumps(stats,indent=1,default=lambda v:v.tolist()))


def compare():
    sys.path.insert(0,str(ENGINE))
    import keyaudit
    a,b=[OUT/'live'/k for k in ['prior','context']]
    x,y=[json.loads((d/'results.json').read_text()) for d in (a,b)]
    result={}
    for k in x:
        row=result[k]=dict(both=all(s[k]['passed'] for s in (x,y)))
        if not row['both']:continue
        row['same']=x[k]['digest']==y[k]['digest']
        if k in ('single','named'):assert row['same']
        if row['same']:continue
        (ns,t,q),(ms,u,r)=[keyaudit.decode((d/(k+'.mid')).read_bytes()) for d in (a,b)]
        assert q==r and [(i,p) for i,j,p,h in ns if h==0]==[(i,p) for i,j,p,h in ms if h==0]
        l={(i,p,h) for i,j,p,h in ns}
        z={(i,p,h) for i,j,p,h in ms}
        if not l^z:continue
        first=min(i for i,p,h in l^z)
        row['first_tick']=first
        # An earlier lift can anticipate a new onset. Check the first change in
        # either kind of contact, not just the attacks.
        def timeline(ns):
            return sorted([(a,'on',m,h) for a,b,m,h in ns]+[(b,'off',m,h) for a,b,m,h in ns])
        seq=[timeline(events) for events in (ns,ms)]
        diff=min(set(seq[0])^set(seq[1]))
        row['first_contact']=diff
        row['first_contact_s']=[keyaudit.clock(clock)(diff[0])/(q*1.e6) for clock in (t,u)]
        assert row['first_contact_s'][0]==row['first_contact_s'][1]
        assert [v for v in seq[0] if v[0]<diff[0]]==[v for v in seq[1] if v[0]<diff[0]]
        row['first_prior_change']=next(([i,j] for i,j in zip(x[k]['proposals'],y[k]['proposals'])
                                      if i[:-1]==j[:-1] and i[-1]!=j[-1]),None)
        row['first_notes']=[[p for i,p,h in sorted(group) if i==first] for group in (l,z)]
        row['seconds']=[keyaudit.clock(clock)(first)/(q*1.e6) for clock in (t,u)]
        row['same_tempo_prefix']=[a for a in t if a[0]<=first]==[a for a in u if a[0]<=first]
        row['same_history']=[(i,min(j,first),p,h) for i,j,p,h in ns if i<first]==[
                            (i,min(j,first),p,h) for i,j,p,h in ms if i<first]
        row['warning_deltas']={k2:y[k]['checks'].get(k2,0)-x[k]['checks'].get(k2,0)
                               for k2 in ('weak','missing','cadential_gaps')}
    (OUT/'live/compare.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result)


if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1] in ('prior','context'):
        run(sys.argv[1])
    else:
        build()
        for mode in ('prior','context'):
            subprocess.run([sys.executable,'-B',__file__,mode],check=True)
        compare()

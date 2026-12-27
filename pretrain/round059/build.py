"""Seal an elapsed-time reader from the pinned R058 tree."""
from pathlib import Path
from hashlib import sha256
import json, sys, shutil, zipfile
D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round059'
sys.path.insert(0, str(D.parent))
from round025.build import edit, hashes, seal
PIN = '03d361d45d47daa63d533d953294c09a55bb45fe5ce20baef46850a7a48433eb'
BASE = L.parent / 'round058/player-19c3d6059941.zip'


def replace(path, start, stop, new):
    text = path.read_text()
    first = text.index(start)
    edit(path, text[first:text.index(stop,first)], new)


def stage(player):
    assert sha256(BASE.read_bytes()).hexdigest() == PIN
    with zipfile.ZipFile(BASE) as z:
        files = json.loads(z.read('r058/manifest.json'))['files']
        z.extractall(player, sorted(files))
    assert hashes(player) == files
    dest = player / 'r059'
    dest.mkdir()
    for name in ('free59.py','pace59.json'):
        shutil.copyfile(D / name, dest / name)
    reader = player / 'reader.py'
    for before, after in [('ContinuoNet R058','ContinuoNet R059'),('def round058(','def round059('),
         ('round056 = round058','round056 = round058 = round059'),
         ('verified58 = verified56','verified59 = verified58 = verified56'),("model='R058'","model='R059'")]:
        edit(reader, before, after)
    stroke = player / 'r024/strokes/strokes24.py'
    edit(stroke, "trace['model']!='R058'", "trace['model']!='R059'")
    edit(stroke, 'untreated R058 reference', 'untreated R059 reference')

    edit(stroke,'def _path(s, keys, mode):','def _path(s, keys, mode, seed, slot):')
    edit(stroke,'else _path(s,list(keys),mode))','else _path(s,list(keys),mode,q["seed"],i))')
    replace(stroke,'        # Three short sweeps', "    if mode=='crush':", """        from r059 import free59
        return free59.brush(seed,slot,keys)
""")
    # The base trajectory screens for adequate space. Each actual period
    # is known only when the incoming harmony is played.
    choose = player / 'r054/perform54.py'
    replace(choose,'        from r056 import shape56','        bridge=request.get', '''        if min(s['d']*t for s,t in zip(run,periods))<.59:continue
''')
    edit(choose,'rate=rate,bridge=bridge',"clock='free',bridge=bridge")
    flow = player / 'r054/flow54.py'
    replace(flow,'def grid(', 'def articulate(', 'from r059 import free59\n\n\n')
    edit(flow,"kind='tremolo',gate=1.73","kind='tremolo',gate=1.73,final=True")
    edit(flow,"if x==m),end)","if x==m),None)")
    edit(flow,'again-kb.ticks(.056),end-kb.ticks(.058))',
              'end-kb.ticks(.058 if final or j+1<len(times) else .007))\n        if again is not None:u=min(u,again-kb.ticks(.056))')
    replace(flow,'    grid0=grid(', '    import grips04', '''    onset,carry=free59.run(p,request,previous,j)
    if len(onset)<6:return
    final=j+1==start+request['count']
''')
    edit(flow,'times=grid0.copy()', 'times=onset.copy()')
    edit(flow,'pitches,kb,gate=gate)', 'pitches,kb,gate=gate,final=final)')
    edit(flow,'times=times,pitches=pitches,gate=gate,','times=times,pitches=pitches,gate=gate,carry59=carry,')
    change = player / 'r054/change54.py'
    replace(change,'        return (pitches[-k-1]',"    if mode=='repeat':",'''        from r059 import free59
        return free59.approach(pitches,before,m,k)
''')
    replace(change,'            t0=p.b-p.kb.ticks(.120)','            return dict(kind=mode,m=m,left=', '''            pitches[-1]=m
''')
    replace(change,'            t0=p.b-p.kb.ticks(.218)','            return dict(kind=mode,m=m,left=', '''            pitches[-2:]=[m,x]
''')
    replace(change,'    # Absorb the phase', '    return k\n','')
    close = player / 'r054/ending54.py'
    edit(close,'from . import flow54','from . import flow54\nfrom r059 import free59')
    replace(close,'    lead=min(', '    rank=2','')
    replace(close,"        if mode=='combined':", '        if kb.sec(last-times[-1])', '''        if mode=='combined' and len(fresh)!=3:continue
        performance=free59.finish(p,i,mode,space,grip,aux)
        if not performance:continue
        lead,seq,gaps=performance
        start=first+tick(lead)
        times=[start+tick(sum(gaps[:j])) for j in range(len(seq))]
''')
    edit(close,'t+tick(dt*1.68)','t+round((times[j+1]-t)*1.68)')
    body = player / 'voice20.py'
    replace(body, '        # Soft shoulders','        return self.kb.sec(self.kb.ticks(value))', '''        from r059 import free59
        value=min(high,free59.shake(value,self.school,len(prefix)))
''')
    edit(body,'budget-sum(gaps)<.172','budget-sum(gaps)<.151')
    # The inflection fitter must not immediately flatten the new fast
    # contour to its old minimum. Preserve duration of written divisions.
    shaping = player / 'voice13.py'
    edit(shaping,'        minimum=[.084]*n;maximum=[]', '''        fast=(not written and fit.get('body_source')=='pulse20' and i not in self.level)
        floor=.0755 if fast else .084
        minimum=[floor]*n;maximum=[]''')
    edit(shaping,'            if gap<.08:return timing','            if gap<floor-.004:return timing')
    # Only a fresh, free broken grip. Written and held parts have their
    # own rhythmic obligations. Earlier random draws remain in order.
    play = player / 'play.py'
    edit(play,'        for j,(m,a) in enumerate(zip(order,offsets)):', '''        if (not (fixed or enter or leave or carry or active or quiet or probe) and
            len(order)==3 and s.role in ('_','53','6') and not hasattr(s,'approach')):
            from r059 import free59
            offsets=free59.broken(env.seed,i,len(order),duration)
        for j,(m,a) in enumerate(zip(order,offsets)):''')
    # A two-hand sweep must release the shared fifth and octave before
    # the right hand takes them. Keep the same draws for later gestures.
    edit(play,'def rare_roll(s,v,t,end,kb,rng):','def rare_roll(s,v,t,end,kb,rng,seed):')
    edit(play,'rare_roll(s,grip,t,end,kb,rng)','rare_roll(s,grip,t,end,kb,rng,env.seed)')
    replace(play,'    unit=(end-t)/16','    lead=b+12',"""    from r059 import free59
    events=[]
    at=[t]
    for j in range(14):
        at.append(at[-1]+kb.ticks(free59.curve(seed,s.event,'collect',j)))
    for j,m in enumerate([b+third,b+7,b+12],1):
        events.append((at[j],at[4]-kb.ticks(.056 if j==2 else .019),m,'L','collect',True))
""")
    replace(play,'        a=idx(j+', '        events.append((a,b1',"""        rng.uniform(-.08,.08)
        a=at[j]
        if j<11:
            b1=a+round((at[j+1]-a)*rng.uniform(.78,.98))
        else:
            b1=end-kb.ticks(.061)
""")
    note = player / 'README.md'
    note.write_text('# R059 · Free keyboard timing\n\nResearch only. All R058 credits apply.\n\n'+note.read_text())


if __name__ == '__main__':
    p = seal(stage, L, PIN, '059')
    spec = dict(source=p.name, parent=PIN, checkpoint=json.loads((p / 'r059/manifest.json').read_bytes())['sha256'],
                after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D / 'candidate.json').write_text(json.dumps(spec, indent=1) + '\n')
    print(p)

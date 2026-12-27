"""Native free-entry intervention with a measured early stroke. No change to the archive."""
import json,os,sys
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round030'
player=ROOT/'local/round029/player-1d47a3183c3d'
digest=lambda f:sha256(f.read_bytes()).hexdigest()
read=lambda f:json.loads(f.read_bytes())
frozen=read(HERE/'cues/frozen.json')
assert digest(HERE/'cues/frozen.json')=='2149706f8201cfaa2beb2ef51c0ff062855dda4f83a0bf37280e3f8728254a5e'
assert digest(player.with_suffix('.zip'))==frozen['archive']
assert all(digest(player/k)==v for k,v in read(player/'r029/manifest.json')['files'].items())
os.chdir(player)
sys.path.insert(0,str(player))
sys.path.insert(1,str(HERE.parent/'round029'))
import numpy as np
import keyaudit,reader,voice14
from r025.returns import echo25
from r027 import memory27 as net
from r024.ledger24 import fingerprint,canonical
from timeline29 import append,test

def dump(path,obj):
    path.write_bytes(canonical(obj)+b'\n')


def trace(p):
    return p['round024']['join29']


def physical(p):
    body=trace(p)['after']['body']
    assert body['starts']==[0]
    return body['physical']


def history(p,meter,n=4):
    # The following preview bass is only the clock boundary. No attack on it
    # contributes. For a target, close the single interval at the current bass.
    part=physical(p)
    t=keyaudit.clock(part['tempo'])
    bass=[(round(at*960),m,t(round(at*960))) for m,at,*_ in p['bass'][:n+1]]
    rows=part['rows']
    assert sorted((r['tick'],r['pitch']) for r in rows if r['track']==0 and r['tick']<bass[-1][0])==[(a,m) for a,m,u in bass[:-1]]
    hits=[(r['tick'],r['pitch'],t(r['tick'])) for r in rows if r['tick']<bass[-1][0] and r['track']==2]
    return net.observe(p['structure'][:n],meter,bass,hits,n)


def advance(whole,p):
    seq=append(whole,physical(p),trace(p)['pause_ms'])
    assert test(seq)
    return seq


def equal_start(pair,begin,end=None):
    a,b=pair
    assert a['structure']==b['structure'] and a['registration']==b['registration']
    assert a['bass']==b['bass'] and a['instrument']==b['instrument']
    assert trace(a)['pause_ms']==trace(b)['pause_ms']
    x,y=map(physical,pair)
    assert x['tempo']==y['tempo'] and x['cut']==y['cut']
    def keep(t,m):return t!=2 or m<begin or (end is not None and m>=end)
    def witness(phys):
        return sorted(canonical(n) for n in phys['rows'] if keep(n['track'],n['tick']))
    def actions(p):
        return sorted(canonical(n) for n in p['actions'] if round(n['on']*960)<x['cut'] and
                      keep(2 if n['hand']=='R' else 0,round(n['on']*960)))
    return witness(x)==witness(y) and actions(a)==actions(b)


def start(item):
    cfg=item['cfg']
    pair=[reader.chains(**cfg,continuation=dict(keep=4),stroke=s) for s in
          [dict(event=item['k'],mode=m) if m else None for m in (item['modes'] if 'modes' in item else [None,item['mode']])]]
    assert [trace(p)['source'] for p in pair]==item['sha256']
    assert [trace(p)['after']['digest'] for p in pair]==item['after']
    assert [history(p,cfg['meter']) for p in pair]==item['features']
    begin,end=[round(b[1]*960) for b in pair[0]['bass'][1:3]]
    assert equal_start(pair,begin,end)
    return pair


def chain(item,design,lag):
    pair=start(item)
    streams=[[p] for p in pair]
    cfg=item['cfg']
    xs=[history(p,cfg['meter']) for p in pair]
    seq=[advance(None,p) for p in pair]
    failures=[]
    for k in range(1,lag//4):
        seed=310000+100*design+10*int(cfg['instrument']=='organ')+k
        for tries in range(4):
            opts=dict(cfg,seed=seed+tries*2000)
            try:
                pair=[reader.chains(**opts,continuation=dict(keep=4,after=trace(s[-1])['after'])) for s in streams]
            except reader.NoReading:
                failures.append(opts['seed'])
                continue
            break
        else:return dict(failed=failures)
        assert reader.verified29(pair[0])==reader.verified29(pair[1])
        assert physical(pair[0])==physical(pair[1])
        assert trace(pair[0])['pause_ms']==trace(pair[1])['pause_ms']
        assert pair[0]['registration']==pair[1]['registration']
        assert trace(pair[0])['after']==trace(pair[1])['after']
        for j,p in enumerate(pair):
            streams[j].append(p)
            xs[j].extend(history(p,cfg['meter']))
            seq[j]=advance(seq[j],p)
    assert xs[0][0]==xs[1][0] and xs[0][2:]==xs[1][2:] and xs[0][1][1:]==xs[1][1][1:]
    assert (xs[0]!=xs[1])==item['changed'] and len(xs[0])==lag
    return dict(xs=xs,after=trace(pair[0])['after'],seq=seq,failures=failures,streams=streams)


@contextmanager
def intervene(prior,mode):
    """At the stock gate record exact pre-sample logits and shared noise.
    The only applied bias is the frozen, unscaled R027 correction.
    """
    native=echo25.adjust
    original=voice14.Player.decide14
    def adjust(self,i,head,z):
        z=native(self,i,head,z)
        if (head!=1 or i!=1 or len(z)!=3 or not self.pool20 or not echo25._free(self,i)):
            return z
        env=self.env
        if env.sl[i].event!=1 or any(len(env.parts[n])!=1 for n in range(2)):
            return z
        meter=echo25._meter(env.tag,env.meter)
        hits=self.kb.notes[:self.initial]
        bass=[(n['a'],n['m'],n['onset']) for n in hits if n['bass']]
        assert len(bass)==1 and self.a==self.kb.start
        bass.append((self.a,env.sl[i].b,self.kb.time))
        upper=[(n['a'],n['m'],n['onset']) for n in hits if n['hand']=='R']
        completed=net.observe([vars(env.sl[0])],meter,bass,upper,1)
        xs=prior+completed
        change=0. if mode=='trace' else net.score(xs,len(prior),mode)
        self.log[-1]['test30']=dict(last=completed,mode=mode,delta=change,input=fingerprint(xs))
        return [z[0],z[1]-change/2,z[2]+change/2]
    def decide(self,i,head,base,features):
        v=original(self,i,head,base,features)
        if i==1 and head==1 and 'test30' in self.log[-1]:
            logits=np.asarray(base)+np.asarray(features)@self.weights14
            noise=np.random.default_rng([self.random14,i,14001]).gumbel(size=3)
            assert int(np.argmax(noise+logits))==v[0]
            self.log[-1]['test30'].update(logits=logits.tolist(),noise=noise.tolist(),gate=int(v[0]))
        return v
    with patch.object(echo25,'adjust',adjust),patch.object(voice14.Player,'decide14',decide):
        yield


def target(cfg,seed,chain,j,mode='trace',base=None):
    tonic=cfg['key'].removesuffix('m')
    end=tonic+('2' if tonic[0] in 'GAB' else '3')+'*'+str(3 if cfg['meter']=='3/4' else 4)
    opts=dict(cfg,seed=seed,finish=end,continuation=dict(keep=None,after=chain['after']))
    with reader._LOCK,intervene(chain['xs'][j],mode),echo25.matched(base):
        p=reader.chains(**opts)
    reader.verified29(p)
    r=p['voicelines'][1].get('test30')
    if r:
        assert history(p,cfg['meter'],1)==r['last']
        assert r['input']==fingerprint(chain['xs'][j]+r['last'])
        v=p['voicelines'][1]
        if v['entry14']!=('free','plain','ornament')[r['gate']]:
            # The following ornament-family draw can still choose plain.
            assert r['gate']==2 and v['entry14']==v['mr04']['family']=='plain'
    return p,r


def screen(cfg,seed,context):
    try:p,r=target(cfg,seed,context,0)
    except reader.NoReading:return dict(seed=seed,status='source declined')
    out=dict(seed=seed,midi=trace(p)['source'],history=trace(p)['after']['digest'])
    if not r:return dict(out,status='no free gate')
    xs=[a+r['last'] for a in context['xs']]
    lag=len(xs[0])-1
    corrections=[net.score(x,lag,'full') for x in xs]
    for mode in ('recent','prior-muted','cue-muted','timing'):
        assert net.score(xs[0],lag,mode)==net.score(xs[1],lag,mode)
    z=np.array(r['logits'])+np.array(r['noise'])
    winners=[int(np.argmax(z+[0.,-c/2,c/2])) for c in corrections]
    return dict(out,status='switch' if winners[0]!=winners[1] else 'same',
                corrections=corrections,winners=winners,gate=r)


def selected():
    pairs=read(HERE/'cues/pairs.json')+read(HERE/'cues/controls.json')
    designs=list(dict.fromkeys(s['design'] for s in frozen['cases']))
    for i,d in enumerate(designs):
        for board in ('harpsichord','organ'):
            group=[r for r in pairs if r['design']==d and r['cfg']['instrument']==board]
            for state in (True,False):
                chosen=next((r for r in group if r['changed']==state),None)
                if chosen:
                    for lag in (8,16):
                        yield i,lag,chosen


def main():
    for i,lag,r in selected():
        key=f"{i}-{r['cfg']['instrument'][:1]}-{lag}-"+('cue' if r['changed'] else 'control')
        if len(sys.argv)>1 and not key.startswith(sys.argv[1]):continue
        run=chain(r,i,lag)
        if 'failed' in run:
            dump(LOCAL/(key+'.json'),dict(key=key,item=r,design=i,lag=lag,failed=run['failed']))
            print(key,'declined',run['failed'],flush=True)
            continue
        seeds=range(320001,320097) if r['changed'] else [320001]
        rows=[screen(r['cfg'],seed,run) for seed in seeds]
        print(key,Counter(t['status'] for t in rows),flush=True)
        result=dict(panel=digest(HERE/'cues/pairs.json'),plan=digest(HERE/'PLAN.md'),source=digest(Path(__file__)),
                    key=key,lag=lag,design=i,item=r,after=run['after']['digest'],xs=run['xs'],failures=run['failures'],
                    bridge=[p['seed'] for p in run['streams'][0]],rows=rows)
        dump(LOCAL/(key+'.json'),result)
if __name__=='__main__':main()

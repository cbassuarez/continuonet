"""Verified local release variants for a separate Web Audio measurement."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import ast,json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round032/panel'
SEAL=ROOT/'local/round031/player-a3989ae6308c'
PINS={
 'local/round031/player-a3989ae6308c.zip':'77a7e48f9af4ec6aa5306d70cec829e0b9ea48dadc98c770f97e78ae44604169',
 'local/round031/player-a3989ae6308c/r031/manifest.json':'d1b141bae1d694645ae162f072cc2e4d3ef4ea355ca635630ff10381604edf81',
 'local/round027/bass/panel.json':'b9882a4c797e7104c3abf71b465f0c34103cc3ad1f211e5ad49fb0fb4119c5ab',
 'pretrain/round027/bass/play27.py':'5314b63d97bf52d25dec6fa796cabee7318d3de94b2a7503987af3ae023dae82',
 'pretrain/round031/physical/probe.py':'9e41b03bae63e4c65ebc9686b82a8330764f5efdb73f9234151376e015750d8c',
 'pretrain/round031/physical/probe.json':'3984cd1c250a7aaa7e43079158651877f5e8c43c43157b51523cb294fc99cad4',
 'pretrain/round031/physical/flank.json':'c33fbd680e804116347cfc97ab548b6642d63a37bfabc1774223daa0bd89efca',
 'pretrain/round031/takes.json':'51dfc70c7bbada0cbd4304e2f1b0b71ad5d066e87d45ff07360f3e7373893dda'}
STEPS=(0,40,80,120,160)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def start():
    for name,h in PINS.items():
        assert sha(ROOT/name)==h,name
    meta=json.loads((SEAL/'r031/manifest.json').read_bytes())
    for name,h in meta['files'].items():
        assert sha(SEAL/name)==h,name
    os.chdir(SEAL)
    sys.path[:0]=[str(SEAL),str(ROOT/'pretrain/round031/physical')]
    return meta['sha256']


def selected():
    import probe
    # Recover only the literal line dictionary, without importing experiments or fits.
    text=(ROOT/'pretrain/round027/bass/play27.py').read_text()
    cycle,lines=ast.parse(text[text.index('CYCLE ='):text.index('SEEDS =')]).body
    common=ast.literal_eval(cycle.value)
    entries={ast.literal_eval(k):v for k,v in zip(lines.value.keys,lines.value.values,strict=True)}
    for r in json.loads((ROOT/'local/round027/bass/panel.json').read_bytes()):
        for v in r.get('played',()):
            line=entries[r['name']]
            assert isinstance(line,ast.Call) and line.func.id=='dict' and not line.args
            args={kw.arg:common if isinstance(kw.value,ast.Name) and kw.value.id=='CYCLE'
                  else ast.literal_eval(kw.value) for kw in line.keywords}
            cfg=dict(dict(seed=r['seed'],key='C',meter=4,bpm=72,instrument='harpsichord',school='continuo'),
                     **args)
            yield 'dev',r['name'],cfg,v['event'],v['output'],v['digest']
    for r in json.loads((ROOT/'pretrain/round031/physical/probe.json').read_bytes())['sites']:
        cfg=probe.config(r['name'],r['seed'],r['school'])
        yield 'eval',r['name'],cfg,r['event'],r['sha'],None
    for r in json.loads((ROOT/'pretrain/round031/physical/flank.json').read_bytes())['winners']:
        if not r['clean']:
            continue
        major=r['degree']=='V'
        name='flank-'+('major' if major else 'minor')
        third='85n3' if major else '853'
        cfg=dict(text=f"C3*2 {r['head']} | Ab2:763*2 G2:{third}*2",key='Cm',meter=4,bpm=70,
                 school='continuo',instrument='harpsichord',seed=r['seed'])
        yield 'eval',name,cfg,r['event'],r['sha'],r['source']


def schedule(p,i):
    import reader,record,keyaudit,acoustics11
    data=reader.verified31(p)
    midi,tempo,ppq=keyaudit.decode(data)
    assert ppq==960
    clock=keyaudit.clock(tempo)
    sec=record.clock(p)[1]
    left=[]
    tracks=[]
    notes=[]
    ticks=[]
    next_note=None
    for j,(n,rank) in enumerate(zip(p['actions'],acoustics11.registered(p),strict=True)):
        h=0 if n['bass'] else 1 if n['hand']=='L' else 2
        a,b=round(ppq*n['on']),round(ppq*n['end'])
        tracks.append(h)
        ticks.append((a,b,n['m'],h))
        notes.append([n['m'],sec(n['on']),sec(n['end']),int(rank)])
        assert max(abs(notes[-1][u]-clock(t)/960e6) for u,t in ((1,a),(2,b)))<1.e-10
        if n['event']==i and h!=2:
            left.append(j)
        if n['event']==i+1 and h==0:
            assert next_note is None
            next_note=j
    assert sorted(ticks)==midi and next_note is not None
    bass=[sec(t) for m,t,*rest in p['bass']]
    assert notes[next_note][1]==bass[i+1] and notes[left[0]][1]==bass[i]
    return dict(notes=notes,bass=bass,length=sec(p['length']),left=left,next=next_note,
                tracks=tracks,sha=sha256(data).hexdigest())


def native(p):
    import reader,keyaudit,substitution15
    from r029 import join29
    from r024.strokes.strokes24 import _validate
    data=reader.verified31(p)
    _validate(p,data)
    notes,tempo,ppq=keyaudit.decode(data)
    assert keyaudit.scan(notes,tempo,ppq)['passed']
    assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    physical=reader.performance(p)['summary']['physical']
    assert not physical['missing'] and not physical['unresolved_exact']
    log=join29.judge(p,dict(after=None,keep=None),None,projection=None)
    assert not log['pause_ms'] and not log['edits'] and not log['after']['body']['owed']
    return data


def variant(p,q,t,i,ms):
    import reader,keyaudit,record
    from r024.bank import turn24
    from r024 import ledger24
    log=deepcopy(q['round024']['pince'])
    choice,=log['decisions']
    first,aux,back=choice['notes']
    start,stop,m=back
    mpb=p['trajectory'][i]['mpb']
    end=stop-round(ms*960000/mpb)
    old=reader.verified31(q)
    notes,tempo,ppq=keyaudit.decode(old)
    clock=keyaudit.clock(tempo)
    whole=clock(stop)-clock(first[0])
    sustain=clock(end)-clock(start)
    actual=(clock(stop)-clock(end))/960000
    result=dict(ms=ms,end=record.clock(q)[1](end/960),end_tick=end,actual_ms=actual,
                sustain_ms=sustain/960000,share=sustain/whole,ok=False,reason=None)
    if sustain<310*960000 or 100*sustain<55*whole:
        reason=[]
        if sustain<310*960000:
            reason.append('<310ms')
        if 100*sustain<55*whole:
            reason.append('<55%')
        return dict(result,reason=' and '.join(reason))
    back[1]=end
    try:
        # Use the R031 native insertion with a single changed terminal tick.
        v=turn24._try(p,choice,log)
        v['round024']['pince']=log
        v['round024']['evidence']=ledger24.evidence(v)
        data=native(v)
    except (ValueError,AssertionError) as error:
        return dict(result,reason='native: '+(str(error) or 'failed check')[:120])
    assert (data==old)==(ms==0)
    changes,tc,newppq=keyaudit.decode(data)
    expected=list(notes)
    expected.remove((start,stop,m,1))
    expected.append((start,end,m,1))
    assert ppq==newppq and tempo==tc and sorted(expected)==changes
    for key in ('structure','registration','voicelines','counterpoint','trajectory','bass','key','cadential'):
        assert v[key]==q[key]==p[key]
    fingers=deepcopy(q['fingering']['assignments'])
    anchor,=[f for f in fingers if f['track']==1 and f['tick']==start and f['pitch']==m]
    anchor['end']=end
    assert v['fingering']['assignments']==fingers
    check=deepcopy(t)
    check['notes'][t['left'][2]][2]=result['end']
    check['sha']=sha256(data).hexdigest()
    assert schedule(v,i)==check
    return dict(result,ok=True,sha=check['sha'])


def panel(name,cfg,i):
    import reader
    p=reader.chains(**cfg)
    q=reader.chains(**cfg,pince={'event':i})
    assert q['round024']['pince']['status']=='explicit'
    native(p)
    native(q)
    a,b=schedule(p,i),schedule(q,i)
    assert a['bass']==b['bass'] and a['length']==b['length']
    assert len(a['left'])==1 and len(b['left'])==3
    assert [b['tracks'][j] for j in b['left']]==[0,1,1]
    def other(t):
        return [(n,h) for j,(n,h) in enumerate(zip(t['notes'],t['tracks'])) if j not in t['left']]
    assert other(a)==other(b)
    plain=a['notes'][a['left'][0]]
    one,neighbor,final=[b['notes'][j] for j in b['left']]
    assert plain[:2]==one[:2] and plain[0]==final[0] and plain[2]==final[2]
    assert one[2]<neighbor[1]<neighbor[2]<final[1]<final[2]<=b['bass'][i+1]
    if name.startswith('flank-') and cfg['seed']==71102:
        saved=json.loads((ROOT/'pretrain/round031/takes.json').read_bytes())['cases']
        assert a['sha']==saved[name+'-plain']['sha256'] and b['sha']==saved[name+'-pince']['sha256']
    options=[variant(p,q,b,i,ms) for ms in STEPS]
    assert options[0]['ok'],options
    return dict(plain=a,turn=b,options=options)


def main():
    checkpoint=start()
    OUT.mkdir(exist_ok=True,parents=True)
    chosen=list(selected())
    assert Counter(r[0] for r in chosen)==Counter(dev=49,eval=25)
    seen={}
    cases=[]
    skipped=[]
    for n,(split,name,cfg,i,old,source) in enumerate(chosen):
        uid=f"{split}-{name}-{cfg['seed']}-{cfg['school']}-{i}"
        data=panel(name,cfg,i)
        plain,turn=data['plain'],data['turn']
        assert old==turn['sha'] and (not source or source==plain['sha']),(uid,old,turn['sha'])
        key=sha256(json.dumps([turn['length'],turn['notes']]).encode()).hexdigest()
        if key in seen:
            skipped.append(dict(id=uid,duplicate=seen[key]))
            continue
        seen[key]=uid
        cases.append(dict(id=uid,split=split,name=name,seed=cfg['seed'],school=cfg['school'],
                          event=i,cfg=cfg,**data))
        if n%8==0:
            print(n,uid,flush=True)
    output=OUT/'panel.json'
    def save(file,obj):
        file.write_text(json.dumps(obj,allow_nan=False,default=lambda v:v.item(),separators=(',',':'))+'\n')
    save(output,dict(checkpoint=checkpoint,cases=cases))
    print('ready',output,len(cases),sha(output),skipped,flush=True)
    report=dict(pins=PINS,checkpoint=checkpoint,panel=sha(output),skipped=skipped,parts={})
    for split in ('dev','eval'):
        rows=[r for r in cases if r['split']==split]
        options=[o for r in rows for o in r['options']]
        report['parts'][split]=dict(sites=len(rows),names=Counter(r['name'] for r in rows),
            unique_parents=len({r['plain']['sha'] for r in rows}),eligible=Counter(o['ms'] for o in options if o['ok']),
            refusals=Counter(o['reason'] for o in options if not o['ok']),
            max_round_ms=max(abs(o['actual_ms']-o['ms']) for o in options),
            min_sustain=min(o['sustain_ms'] for o in options if o['ok']),
            min_share=min(o['share'] for o in options if o['ok']))
    print(report['parts'])
    (HERE/'summary.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()

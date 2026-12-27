"""One process per archive. All fresh calls, including refusal arms."""
from pathlib import Path
import json,sys,traceback
HERE=Path(__file__).resolve().parent
DATA=HERE.parents[2]/'local/round049/transfer'
sys.path.insert(0,str(HERE.parents[1]/'round046/transfer'))
from read46 import init,check,sha,encode,fp,LOCAL
FROZEN='75ebefba476b169da1f56ef9e23449af4caba9fdab5e117f448df73ed4acd613'
ARCHIVES={
 'round048/player-0a2d2d20a6ae':'051ab49748de66a527aaf1162e97aa9a14fb66d9aa38f7c69987c2abb67bf35c'}


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',spec['plan'])
    check(HERE/'design49.py',spec['method'])
    panel=json.loads(check(HERE/'panel.json',spec['panel']))
    return [(k,j,spec['designs'][j['design']]) for k,j in enumerate(panel)]


def read(cfg,stroke):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r024.physical.physical24 import analyze
    from r029 import join29
    from r042 import memory42
    from r024.strokes import strokes24
    try:p=reader.chains(**cfg,**({} if stroke is None else dict(stroke=stroke)))
    except reader.NoReading as e:return dict(status='no reading',reason=str(e))
    except ValueError as e:return dict(status='refused',reason=str(e))
    tr=p['round024']
    assert cfg['instrument']==p['instrument'] and p['seed']==cfg['seed'] and tr['school']==cfg['school']
    raw=reader.verified24(p)
    dec=keyaudit.decode(raw)
    notes,tempo,ppq=dec
    rows=p['fingering']['assignments']
    assert tr['sha256']==sha(raw) and ppq==960 and keyaudit.scan(*dec)['passed']
    assert substitution15.verify(*dec,rows)
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    assert notes==sorted((round(a['on']*960),round(a['end']*960),a['m'],
              0 if a['bass'] else 2 if a['hand']=='R' else 1) for a in p['actions'])
    log=tr.get('strokes24')
    assert (stroke is None)==(log is None)
    status=log['status'] if log else 'ordinary'
    if log:
        assert log['mode']==stroke['mode'] and log['requested']==stroke.get('event')
        assert strokes24.verify(p)==raw
        assert bool(log['applied'])==(status=='explicit')
    ledger=reader.performance(p)
    assert ledger['midi']==sha(raw)
    targets=join29.sevenths(p,None)
    def complete(i):
        try:join29.complete(p,{i:targets[i]},rows)
        except (ValueError,AssertionError) as e:return str(e) or type(e).__name__
        return True
    by_join={i:complete(i) for i in targets}
    try:
        verdict=join29.judge(p,{},None,None)
        assert verdict['pause_ms']==verdict['edits']==0
        assert verdict['after']['body']['physical']['rows']==rows
        judge='accepted'
    except (ValueError,AssertionError) as e:judge=str(e) or type(e).__name__
    physical=analyze(p,dec)['summary']
    assert reader.verified24(p)==raw
    return dict(status=status,midi=sha(raw),ledger=fingerprint(ledger),rows=rows,omit=tr['omit'],protected=sorted(memory42.protected(p)),
            lines_sha=[fingerprint(x) for x in p['voicelines']],
            actual=[[n['i'],n['m'],round(n['on']*960),round(n['end']*960),n['hand'],n['kind']] for n in p['actions']],tempo=tempo,by_join=by_join,judge=judge,log=log,
            registration=fingerprint(p['registration']),structure=p['structure'],physical=physical,
            cadences=p['cadential']['cadences'],trace={k:v for k,v in tr.items() if k.endswith(('43','44','45','46','47'))},
            meta={k:fingerprint(p.get(k)) for k in ('key','meter','instrument','seed','bass','structure','cadential',
                                                   'counterpoint','voicelines','trajectory','registration')},
            lines=[{k:v for k,v in line.items() if k in ('strikes','rank','prior','action','keys')} for line in p['voicelines']])


def attempt(cfg,event):
    try:return read(cfg,event)
    except Exception:return dict(status='error',reason=traceback.format_exc())


def main():
    name=sys.argv[1]
    player=LOCAL/name
    pin=ARCHIVES[name] if name in ARCHIVES else sys.argv[2]
    check(player.with_suffix('.zip'),pin)
    init(player)
    DATA.mkdir(exist_ok=True,parents=True)
    records=[]
    if name in ARCHIVES:
        controls=[]
    else:
        cfg=json.loads((HERE/'controls.json').read_bytes())
        prior=DATA/(Path(next(iter(ARCHIVES))).name+'.json')
        assert sha(prior.read_bytes())==cfg['source'] and FROZEN==cfg['frozen']
        controls=cfg['controls']
    for i,j,d in jobs():
        plain=attempt(j['cfg'],None)
        if plain['status']!='ordinary':print(i,'plain',plain['status'],plain.get('reason','')[:600],flush=True)
        requests=[]
        arms=[]
        if name not in ARCHIVES:
            arms=[('main',None)]
            arms.extend((x['kind'],x['event']) for x in controls if x['index']==i)
            if i in (0,2,16,18):arms.append(('repeat',None))
        for kind,event in arms:
          for mode in ('rise','even'):
            stroke=dict(mode=mode)
            if event is not None:stroke['event']=event
            value=attempt(j['cfg'],stroke)
            if value['status']=='explicit':
                print(i,j['design'],stroke,value['log']['change']['event'],value['judge'],flush=True)
            if value['status'] in ('error','no reading','refused'):
                print(i,stroke,value['status'],value.get('reason','')[:650],flush=True)
            requests.append(dict(kind=kind,stroke=stroke,value=value))
        records.append(dict(index=i,plain=plain,requests=requests))
        if (i+1)%5==0:print(player.name,i+1,flush=True)
    raw=encode(dict(frozen=FROZEN,archive=pin,driver=sha(Path(__file__).read_bytes()),records=records))
    out=DATA/(player.name+'.json')
    if out.exists():assert out.read_bytes()==raw
    else:out.write_bytes(raw)
    print(sha(raw))


if __name__=='__main__':main()

"""One process per archive. All fresh calls, including refusal arms."""
from pathlib import Path
import json,sys,traceback
HERE=Path(__file__).resolve().parent
DATA=HERE.parents[2]/'local/round052/transfer'
sys.path.insert(0,str(HERE.parents[1]/'round046/transfer'))
from read46 import init,check,sha,encode,fp,LOCAL
FROZEN='c44a5d78c835d457f20ecb2d0670023d2daea80a615168fc4218b80d2aa4bda4'
BASE='round051/player-1a7ca55fea43'
ZIP='d94ec6fc4371d3237cf9d22108861b58743d94188c12ea4fbb020bec197bed80'

def jobs():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',spec['plan'])
    check(HERE/'design52.py',spec['method'])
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
    status=log['status'] if stroke else 'ordinary'
    if stroke:
        assert log['mode']==stroke['mode'] and log['requested']==stroke.get('event')
        assert strokes24.verify(p)==raw
        assert bool(log['applied'])==(status=='explicit')
    if log:assert strokes24.verify(p)==raw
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
    from r025.opening import execute25
    clock=keyaudit.clock(tempo)
    grouped=[]
    protected=memory42.protected(p)
    memory=tr.get('memory42',{})
    if memory.get('status')=='accepted':protected.update(range(memory['event']+1))
    for i,s in enumerate(p['structure']):
        event=s['event']
        tick=round(s['t']*960)
        end=tick+round(960*s['d'])
        sec=lambda x:(clock(x)-clock(tick))/960000000
        hits=[(r['pitch'],sec(r['tick']),sec(r['end'])) for r in rows if r['track']==2 and tick<=r['tick']<end]
        shape=execute25.observed(s['b'],sec(end),hits)
        try:
            g=strokes24._group(p,i,'rise')
            reason=None
        except strokes24.Decline as exc:
            reason=str(exc)
        grouped.append(dict(event=event,shape=shape,group=reason is None,reason=reason,
            free=s['event'] not in protected and i not in tr['omit'] and not p['voicelines'][i].get('prior')
                  and p['voicelines'][i].get('action')=='base',
            unblocked=event not in protected,duration=sec(end),hits=len(hits)))
    return dict(status=status,grouped=grouped,memory=memory,midi=sha(raw),ledger=fingerprint(ledger),rows=rows,omit=tr['omit'],protected=sorted(memory42.protected(p)),
            lines_sha=[fingerprint(x) for x in p['voicelines']],
            actual=[[n['i'],n['m'],round(n['on']*960),round(n['end']*960),n['hand'],n['kind']] for n in p['actions']],tempo=tempo,by_join=by_join,judge=judge,log=log,
            registration=fingerprint(p['registration']),structure=p['structure'],physical=physical,
            cadences=p['cadential']['cadences'],trace={k:v for k,v in tr.items() if k.endswith(('43','44','45','46','47','52'))},
            meta={k:fingerprint(p.get(k)) for k in ('key','meter','instrument','seed','bass','structure','cadential',
                                                   'counterpoint','voicelines','trajectory','registration')},
            lines=[{k:v for k,v in line.items() if k in ('strikes','rank','prior','action','keys')} for line in p['voicelines']])


def attempt(cfg,event):
    try:return read(cfg,event)
    except Exception:return dict(status='error',reason=traceback.format_exc())


def main():
    name=sys.argv[1] if len(sys.argv)>1 else BASE
    player=LOCAL/name
    pin=ZIP if name==BASE else sys.argv[2]
    check(player.with_suffix('.zip'),pin)
    init(player)
    DATA.mkdir(exist_ok=True,parents=True)
    records=[]
    for i,j,d in jobs():
        plain=attempt(j['cfg'],None)
        if plain['status']!='ordinary':print(i,plain['status'],plain.get('reason','')[:600],flush=True)
        ctrl=attempt(j['cfg'],dict(mode=j['control'])) if j['control'] else None
        if ctrl and ctrl['status']=='error':print(i,ctrl['reason'][:600],flush=True)
        records.append(dict(index=i,plain=plain,control=ctrl))
        if (i+1)%15==0:print(player.name,i+1,flush=True)
    raw=encode(dict(frozen=FROZEN,archive=pin,driver=sha(Path(__file__).read_bytes()),records=records))
    out=DATA/(player.name+'.json')
    if out.exists():assert out.read_bytes()==raw
    else:out.write_bytes(raw)
    print(sha(raw))


if __name__=='__main__':main()

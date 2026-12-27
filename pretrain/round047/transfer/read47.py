"""One process per archive. All fresh calls, including refusal arms."""
from pathlib import Path
import json,sys,traceback
HERE=Path(__file__).resolve().parent
DATA=HERE.parents[2]/'local/round047/transfer'
sys.path.insert(0,str(HERE.parents[1]/'round046/transfer'))
from read46 import init,check,sha,encode,fp,LOCAL
FROZEN='572682c569858d53703618889e39abc397c6d4b7a269d0eef9570e9e97fd96d9'
ARCHIVES={
 'round046/player-6c38808a3485':'c72976bf240740682c77b42135452cd0d49a6e0e303481c51f882e0519324769',
 'round047/player-03ffe500868c':'53ebd8ff0e2aafb848766c80aea5bb39f00d28154140f20982894d83f0e4e8f7'}


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',spec['plan'])
    check(HERE/'design47.py',spec['method'])
    panel=json.loads(check(HERE/'panel.json',spec['panel']))
    return [(k,j,spec['designs'][j['design']]) for k,j in enumerate(panel)]


def read(cfg,event):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r024.physical.physical24 import analyze
    from r029 import join29
    from r031 import commit31
    try:p=reader.chains(**cfg,**({} if event is None else dict(pince=dict(event=event))))
    except reader.NoReading as e:return dict(status='no reading',reason=str(e))
    except ValueError as e:return dict(status='refused',reason=str(e))
    tr=p['round024']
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
    log=tr.get('pince')
    assert (event is None)==(log is None)
    commit31.check(log,rows)
    status=log['status'] if log else 'ordinary'
    if log:assert log['requested']==event
    targets=join29.sevenths(p,None)
    def complete(i):
        try:join29.complete(p,{i:targets[i]},rows)
        except ValueError as e:return str(e)
        return True
    by_join={i:complete(i) for i in targets}
    try:
        verdict=join29.judge(p,{},None,None)
        assert verdict['pause_ms']==verdict['edits']==0
        assert verdict['after']['body']['physical']['rows']==rows
        judge='accepted'
    except ValueError as e:judge=str(e)
    physical=analyze(p,dec)['summary']
    assert reader.verified24(p)==raw
    return dict(status=status,midi=sha(raw),rows=rows,tempo=tempo,by_join=by_join,judge=judge,log=log,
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
    check(player.with_suffix('.zip'),ARCHIVES[name])
    init(player)
    DATA.mkdir(exist_ok=True,parents=True)
    records=[]
    for i,j,d in jobs():
        sites=[('plain',None),('request',j['event'])]
        if j['control'] is not None:sites.append(('control',j['control']))
        row={'index':i}
        for kind,event in sites:
            value=attempt(j['cfg'],event)
            if value['status']=='error' and i==0:print(value['reason'],flush=True)
            row[kind]=value
        records.append(row)
        if row['request']['status']=='explicit':
            print('explicit',i,j['design'],j['event'],flush=True)
        if (i+1)%8==0:print(player.name,i+1,flush=True)
    raw=encode(dict(frozen=FROZEN,archive=ARCHIVES[name],driver=sha(Path(__file__).read_bytes()),records=records))
    out=DATA/(player.name+'.json')
    if out.exists():assert out.read_bytes()==raw
    else:out.write_bytes(raw)
    print(sha(raw))


if __name__=='__main__':main()

"""One serial native process, local archives only. Keep the real incoming hand fixed."""
from pathlib import Path
import json,sys,traceback
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parent))
from design54 import HERE,PRE,ROOT,OUT
sys.path.insert(0,str(PRE/'round033/recognize'))
import run as fixed33
from run import encode,digest
sys.path.insert(0,str(PRE/'round042/transfer'))
import importlib.util
spec=importlib.util.spec_from_file_location('check42',PRE/'round042/transfer/run.py')
check42=importlib.util.module_from_spec(spec)
spec.loader.exec_module(check42)
PLAYER=ROOT/'local/round053/player-6dcb41c88097'
ZIP='1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525'
LOCK='e04386c32016225d4ed15a2f32e7ca0589bc22173d70b57f265490bdafceb1c9'
def fp(x):return digest(encode(x))


def panel():
    assert __debug__ and sys.dont_write_bytecode
    pinned=json.loads(check42.check(HERE/'frozen.json',LOCK))
    check42.check(HERE/'PLAN.md',pinned['plan'])
    check42.check(HERE/'design54.py',pinned['method'])
    return json.loads(check42.check(HERE/'panel.json',pinned['panel']))


def trial(cfg,width,route,after=None):
    import reader,keyaudit,mr09,substitution15
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r030 import measured30
    from r042 import memory42
    keep=width if route=='lead' else None
    request={} if route=='whole' else dict(continuation=dict(keep=keep,after=after))
    expected=fp([cfg,request])
    if route=='returning' and not after:return dict(status='no predecessor'),None
    count=(2*width+1 if route=='whole' else width+2 if route=='lead' else width+1)
    context=fixed33.fixed(count) if route=='whole' else nullcontext()
    try:
        with context:p=reader.chains(**cfg,**request)
    except (reader.NoReading,ValueError) as err:return dict(status='declined',why=str(err)[-900:]),None
    assert expected==fp([cfg,request])
    tr=p['round024']
    assert tr['style']==cfg.get('style','unspecified') and len(p['bass'])==count and p['seed']==cfg['seed']
    raw=reader.verified53(p)
    dec=keyaudit.decode(raw)
    notes,tempo,ppq=dec
    rows=p['fingering']['assignments']
    assert digest(raw)==tr['sha256'] and ppq==960 and keyaudit.scan(*dec)['passed']
    assert mr09.verify(p,dec)==p['mr09']['joined'] and substitution15.verify(*dec,rows)
    assert check42.keys(rows)==notes
    assert notes==sorted((round(n['on']*960),round(n['end']*960),n['m'],0 if n['bass'] else
              1 if n['hand']=='L' else 2) for n in p['actions'])
    outgoing=None
    judge='accepted'
    info={}
    if route=='whole':
        assert all(v==fixed33.CLOCK for _,v in tempo) and all(r['mpb']==fixed33.CLOCK for r in p['trajectory'])
        try:
            assessment=join29.judge(p,{},None,None)
            assert not assessment['pause_ms'] and not assessment['edits']
        except (ValueError,AssertionError) as exc:judge=str(exc)
        committed=dict(rows=rows,tempo=tempo,cut=round(p['length']*960))
    else:
        log=tr['join29']
        outgoing=log['after']
        body=outgoing['body']
        assert log['source']==digest(raw) and log['before']==(after or {}).get('digest') and log['keep']==keep
        assert fingerprint(body)==outgoing['digest'] and body['closed']==(route!='lead')
        committed=body['physical']
        assert body['starts'][-1]==0 and log['resolved']==(after['body']['owed'] if after else [])
        inc,_,due=join29.portion(p,raw,keep)
        assert check42.keys(inc['rows'])==check42.keys(committed['rows']) and due==body['owed']
        assert committed['cut']==inc['cut'] and encode(inc['tempo'])==encode(committed['tempo'])
        check42.full(after['body']['physical'] if after else None,committed,log['pause_ms'])
        if after:
            for rank,pitch in log['resolved']:
                assert p['structure'][0]['voicing'][rank]==pitch and any(
                   r['track']==2 and r['tick']==0 and r['pitch']==pitch for r in committed['rows'])
        info={k:log.get(k) for k in ('mode','keep','pause_ms','resolved','before','edits','refusals')}
        info.update(owed=due,digest=outgoing['digest'])
    seen=memory42.observations(p,dec)
    if outgoing:
        prior=measured30.checked(after['body'] if after else None)
        assert measured30.checked(outgoing['body'])==(prior+seen)[-16:]
    required=join29.sevenths(p,keep)
    def status(i):
        try:join29.complete(p,{i:required[i]},committed['rows'])
        except (AssertionError,ValueError) as exc:return str(exc)
        return True
    row=dict(status='played',judge=judge,info=info,midi=digest(raw),instrument=p['instrument'],registration=fp(p['registration']),
        structure=p['structure'][:keep],observed=seen,tempo=committed['tempo'],cut=committed['cut'],rows=committed['rows'],
        by_join={k:status(k) for k in required},protected=sorted(memory42.protected(p)),
        cadences=p['cadential']['cadences'],omit=tr['omit'],memory=tr.get('memory42',{}),check=tr.get('pulse33'),
        lines=[{k:r[k] for k in ('slot','pulse33','rank','keys','entry14','prior','action') if k in r} for r in p['voicelines'][:keep]],
        rhythm={k:tr[k] for k in ('strokes24','return40','rehearsal43') if k in tr})
    assert len(row['lines'])==len(seen)==len(row['structure'])
    return row,json.loads(encode(outgoing))


def run(job):
    def capture(cfg,route,past=None):
        try:return trial(cfg,job['width'],route,past)
        except Exception:return dict(status='error',why=traceback.format_exc()),None
    a,prior=capture(job['lead'],'lead')
    result=dict(lead=a)
    for route in ('whole','returning'):
        result[route]={}
        for opt in ('ordinary','dance'):
            arms={}
            base=job[route] if opt=='ordinary' else dict(job[route],upper='dance')
            for label in job['styles']:
                cfg=dict(base,style=label)
                x,_=capture(cfg,route,prior if route=='returning' else None)
                arms[label]=x
            result[route][opt]=arms
    return result


def main():
    prompts=panel()
    assert fixed33.pins(PLAYER,True)['archive']==ZIP
    fixed33.init(PLAYER)
    data=[]
    for j,job in enumerate(prompts):
        row=run(job)
        data.append(row)
        arms=[row['lead']]+[x for k in ('whole','returning') for q in row[k].values() for x in q.values()]
        faults=[r for r in arms if r['status']!='played']
        print(j,len(faults),next((r.get('why','')[-650:] for r in faults),''),flush=True)
    raw=encode(dict(lock=LOCK,archive=ZIP,source=digest(Path(__file__).read_bytes()),rows=data))
    path=OUT/'r053.json'
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    print(digest(raw))


if __name__=='__main__':main()

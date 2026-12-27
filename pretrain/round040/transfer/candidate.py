"""Run the locked ordinary R040 reader. Observe proposals and hearing without changing any decisions."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json
import sys
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,ROOT,LOCAL,init,checked,fp,encode,digest,inspect,arrivals
import baseline

LOCK='e881abb011a05aad73d2dfb2515c0934c475cd584f58632cc86fbea4a50dcd48'
NAME='round040/player-bde17aab1ec4'
ARCHIVE='3eac4387a24716b788807428c470fc25ec4f57c167b626b1d2fac4d9383d8940'
REFERENCE='209565cc4c3c3e0e1d0e5ca04b4835c61c52f458019d3afabbec56505b1a6da7'
DEST=LOCAL/'player-bde17aab1ec4.json'


def measure(item):
    import reader,keyaudit,substitution15,mr09
    from r024.physical.physical24 import analyze
    from r029 import join29
    from r028 import ground28
    from instrument import render
    from r040 import return40
    from r024.voices import voices24
    initial={}
    trace=dict(offers=[],tries=[],screen=[])
    proposals=return40.proposals
    replay=return40.replay
    gate=return40.plan
    def checkpoint(base,p,*a,**kw):
        trace.update(ordinary=p['round022']['sha256'],hand='hand28' in p['round022'],
                     assignments=fp(p['fingering']['assignments']),cadential=fp(p['cadential']),
                     counterpoint=fp(p['counterpoint']))
        return gate(base,p,*a,**kw)
    def propose(base,p,log):
        result=proposals(base,p,log)
        trace['offers']=[deepcopy(route) for _,route in result]
        trace['screen']=deepcopy(log)
        return result
    def attempt(base,p,packet,respond,g,route):
        trace['tries'].append(deepcopy(route))
        return replay(base,p,packet,respond,g,route)
    plan=ground28.plan
    def observe(base,*args,**kwargs):
        # Copy the actually proposed performance on entry. No score, solver or offer edits.
        assert not initial
        initial.update(actions=deepcopy(base['actions']),structure=deepcopy(base['structure']),
                       registration=deepcopy(base['registration']),midi=base['round022']['sha256'])
        trace['strikes']={i:deepcopy(base['voicelines'][i].get('strikes',())) for i in arrivals(item)}
        return plan(base,*args,**kwargs)
    try:
        with (patch.object(ground28,'plan',observe),patch.object(return40,'plan',checkpoint),
              patch.object(return40,'proposals',propose),patch.object(return40,'replay',attempt)):
            p=reader.chains(**item['cfg'])
    except reader.NoReading as exc:
        return dict(status='declined',reason=str(exc))
    tr=p['round024']
    assert tr['model']=='R040' and tr['seed']==item['cfg']['seed']
    assert tr['instrument']==p['instrument']==item['cfg']['instrument'] and tr['school']==item['cfg']['school']
    assert initial['midi']==tr['ground28']['source']
    assert initial['registration']==p['registration']
    midi=reader.verified24(p)
    raw=keyaudit.decode(midi)
    notes,tempo,ppq=raw
    rows=p['fingering']['assignments']
    assert ppq==960 and digest(midi)==tr['sha256']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert notes==sorted((round(n['on']*ppq),round(n['end']*ppq),n['m'],
                         0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    summary=analyze(p,raw)['summary']
    try:
        join29.complete(p,join29.sevenths(p,None),rows)
        complete=True
    except (ValueError,AssertionError) as exc:complete=str(exc)
    assert reader.verified24(p)==midi
    tag=tr.get('return40')
    if tag:
        route=tag['route']
        rank=route['rank']
        line=p['voicelines'][route['slot']]
        assert line['type']=='return40' and line['heard20']['activity']
        assert line['heard20']['attacks']==len(route['notes'])+1
        assert list(line['strikes'][rank])==[(m,x,y) for x,y,m in route['notes']]
        assert trace['cadential']==fp(p['cadential']) and trace['counterpoint']==fp(p['counterpoint'])
        hearing=voices24.audit(p)
        rows40=[voice['voices'] for action,voice in zip(p['actions'],hearing['rows'],strict=True)
                if action['hand']=='R' and action['i']==route['slot'] and action['kind'].startswith('diminution-')]
        assert rows40==[['v'+str(rank)]]*len(route['notes'])
        assert not summary['missing']
    return dict(status='played',initial=initial,model=tr['model'],tag=tag,return_trace=trace,
                registration=fp(p['registration']),tuning_exact=p['temperament']==render.tuning(n['m'] for n in p['actions']),
                keyboard=True,assigned=True,ledger=True,midi=digest(midi),fingers=fp(rows),assignments=rows,
                clock=tempo,notes=notes,actions=p['actions'],structure=p['structure'],
                score={k:p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')},
                ground=tr.get('ground28',{}),details=tr['details']['approaches'],omit=tr['omit'],
                complete=complete,unresolved=summary['unresolved_exact'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'])


def trial(payload):
    index,item=payload
    try:
        r=json.loads(encode(measure(item)))
        return dict(index=index,audit=inspect(item,r),**r)
    except Exception:return dict(index=index,status='error',error=traceback.format_exc())


def main():
    checked(HERE.parent/'LOCK.md',LOCK)
    checked((ROOT/'local'/NAME).with_suffix('.zip'),ARCHIVE)
    panel,base,pins=baseline.load(REFERENCE)
    pins.update(candidate=ARCHIVE,lock=LOCK,run=digest(Path(__file__).read_bytes()))
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(NAME,)) as pool:
        for i,r in enumerate(pool.map(trial,enumerate(panel))):
            assert r['index']==i
            rows.append(r)
            if 'error' in r and sum('error' in x for x in rows)<3:print(i,r['error'],flush=True)
            if r.get('tag'):
                tag=r['tag']
                t=tag['route']
                print('changed',i,panel[i]['design'],panel[i]['degree'],panel[i]['cfg']['instrument'],
                      t['slot'],t['role'],t['shift'],len(t['notes']),'reference',tag['reference']==base[i]['midi'],
                      'complete',r['audit']['complete'],flush=True)
            if (i+1)%16==0:
                (LOCAL/'progress.json').write_bytes(encode(rows))
                print('finished',i+1,flush=True)
    data=encode(dict(pins=pins,results=rows))
    if DEST.exists():assert data==DEST.read_bytes()
    else:DEST.write_bytes(data)
    print('captured',digest(data))
    assert all('error' not in r for r in rows)


if __name__=='__main__':main()

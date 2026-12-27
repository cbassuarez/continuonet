"""Capture ordinary R041, including observed contacts and the accepting history event."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json
import sys
import traceback
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=ROOT/'pretrain/round040/transfer'
DATA=ROOT/'local/round041/transfer'
sys.path.insert(0,str(OLD))
import baseline
from capture import init,checked,fp,encode,digest,inspect,arrivals

R39='209565cc4c3c3e0e1d0e5ca04b4835c61c52f458019d3afabbec56505b1a6da7'
R40='d0d38529750bad9853a3b27e178c2aee9e8049e278fbfcb8e86a80f993bf3e0f'
PREVIOUS=ROOT/'local/round040/transfer/player-bde17aab1ec4.json'
PINNED={'capture.py':'e2a8d45e1d2e866abdacc09aee7564d452e66f959d90e583422e9850c116f355',
        'baseline.py':'c84a2a4748653acef8964244cc34f8b935d3a778de42ab2bfa5c3741f1efb746',
        'check40.py':'75024b6262d7672ea12dfbd8783323599fbfb11a8f8cfd68752b0a185a993701',
        'candidate.py':'237210fa690c3d234ec3f150e8702d1eb5f9ceadff57690020bec6a14c0b4d54'}


def inputs(player):
    for k,h in PINNED.items():checked(OLD/k,h)
    panel,base,pins=baseline.load(R39)
    previous=json.loads(checked(PREVIOUS,R40))['results']
    assert len(panel)==len(base)==len(previous)==128
    assert player.parent==DATA.parent
    checked(player.with_suffix('.zip'),'363939e17388e1240a1f0259dd7a4b97d9613a18022becb326f0eeeb5b0f1dd3')
    return panel,base,previous,dict(r039=R39,r040=R40,r041=digest(player.with_suffix('.zip').read_bytes()),
                    panel=pins['panel'],player=player.name,plan=digest((HERE/'PLAN.md').read_bytes()),
                    capture=digest(Path(__file__).read_bytes()),prior=PINNED)


def measure(item):
    import reader,keyaudit,substitution15,mr09
    from r024.physical.physical24 import analyze
    from r029 import join29
    from r028 import ground28
    from instrument import render
    import choice20,voice20
    from r040 import return40
    from r024.voices import voices24
    initial={}
    # Observe sign input where the archive consumes it. Keep the final successful
    # segment separate from any abandoned proposal or failed attempt.
    active=[]
    sign_writes=[]
    segment=voice20.Player.segment
    add=choice20.Archive.add
    def hear(s,i,*args,**kwargs):
        active.append((s,i))
        try:
            return segment(s,i,*args,**kwargs)
        finally:active.pop()
    def store(archive,item,outcome):
        result=add(archive,item,outcome)
        if active:
            player,i=active[-1]
            row=player.log[-1]
            if archive is player.written20 and row.get('type') in ('return40','return41'):
                rank,=[j for j,x in enumerate(player.descriptors) if x is item]
                sign_writes.append(dict(slot=i,rank=rank,sign=outcome,stored=archive.events[-1],
                                strikes=deepcopy(row['strikes']),event=len(archive.events)-1))
        return result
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
        with (patch.object(voice20.Player,'segment',hear),patch.object(choice20.Archive,'add',store),
              patch.object(ground28,'plan',observe),patch.object(return40,'plan',checkpoint),
              patch.object(return40,'proposals',propose),patch.object(return40,'replay',attempt)):
            p=reader.chains(**item['cfg'])
    except reader.NoReading as exc:
        return dict(status='declined',reason=str(exc))
    tr=p['round024']
    assert tr['model']=='R041' and tr['seed']==item['cfg']['seed']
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
    tag=tr.get('return40',tr.get('return41'))
    heard=None
    if tag:
        route=tag['route']
        rank=route['rank']
        line=p['voicelines'][route['slot']]
        assert line['type'] in ('return40','return41') and line['heard20']['activity']
        assert line['heard20']['attacks']==len(route['notes'])+1
        assert list(line['strikes'][rank])==[(m,x,y) for x,y,m in route['notes']]
        assert trace['cadential']==fp(p['cadential']) and trace['counterpoint']==fp(p['counterpoint'])
        hearing=voices24.audit(p)
        rows40=[voice['voices'] for action,voice in zip(p['actions'],hearing['rows'],strict=True)
                if action['hand']=='R' and action['i']==route['slot'] and action['kind'].startswith('diminution-')]
        assert rows40==[['v'+str(rank)]]*len(route['notes'])
        assert not summary['missing']
        writes=[r for r in sign_writes if r['slot']==route['slot'] and r['strikes']==line['strikes']]
        heard=dict(line=deepcopy(line),voice=rows40,history=writes[-1] if writes else None,
                   next_choice=deepcopy(p['voicelines'][route['slot']+1].get('choice20')))
    return dict(status='played',initial=initial,model=tr['model'],hearing=heard,tag=tag,return_trace=trace,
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
    player=Path(sys.argv[1]).resolve()
    panel,base,prior,pins=inputs(player)
    name=str(player.relative_to(ROOT/'local'))
    rows=[]
    DATA.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(name,)) as pool:
        for i,r in enumerate(pool.map(trial,enumerate(panel))):
            assert r['index']==i
            rows.append(r)
            if 'error' in r and sum('error' in v for v in rows)<=2:print(i,r['error'],flush=True)
            if r.get('tag'):
                t=r['tag']['route']
                h=r['hearing']
                print(i,'slot',t['slot'],'rank',t['rank'],'shift',t['shift'],
                      'hearing',h['line']['heard20'],'stored',bool(h['history']),flush=True)
            if (i+1)%16==0:
                (DATA/'progress.json').write_bytes(encode(rows))
                print('finished',i+1,flush=True)
    raw=encode(dict(pins=pins,results=rows))
    target=DATA/(player.name+'.json')
    if target.exists():assert target.read_bytes()==raw
    else:target.write_bytes(raw)
    print('captured',digest(raw))
    assert not any('error' in r for r in rows)


if __name__=='__main__':main()

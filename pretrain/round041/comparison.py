"""All original exposed requests, R040 ordinary outcome, R041 and clock-only control."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
import json,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round040 import replay as prior
from round040.replay import read,digest,init
WORK=prior.ROOT/'local/round041'
PLAYERS=[prior.PLAYERS[1],WORK/'player-724c04d7e33e']
ARCHIVE='363939e17388e1240a1f0259dd7a4b97d9613a18022becb326f0eeeb5b0f1dd3'


def check(item):
    import reader,substitution15,keyaudit,mr09
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r041 import listen41
    from r040 import return40
    task,previous=item
    r=prior.pair(task)
    p=r['final']
    q=reader.chains(**r['cfg'])
    trace=q['round024']
    assert trace['model']=='R041' and previous['index']==r['index'] and previous['panel']==r['panel']
    raw=keyaudit.decode(reader.verified41(q))
    assert raw[1:]==keyaudit.decode(r['final_midi'])[1:]
    rows=q['fingering']['assignments']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(q,raw)==q['mr09']['joined']
    assert sorted(map(return40.contact,rows))==raw[0]
    new=trace.get('return40')
    assert previous['changed']==bool(new)
    for key in ('seed','structure','registration','counterpoint','bass','key','instrument','expanded'):
        assert q[key]==p[key]
    assert p['round024']['ground28']==trace['ground28']
    result=dict(index=r['index'],panel=r['panel'],changed=bool(new),midi=trace['sha256'],
                fingers=fingerprint(rows),earlier=previous['midi'])
    if not new:
        assert result['midi']==previous['midi'] and result['fingers']==previous['fingers']
        assert p['actions']==q['actions']
        return result
    join29.complete(q,join29.sevenths(q,None),rows)
    route=new['route']
    i=route['slot']
    assert i==previous['slot'] and route['role']==previous['role'] and route['rank']==previous['rank']
    assert abs(route['shift']-previous['shift'])<=1
    slot=q['structure'][i]
    t=round(slot['t']*960)
    z=round((slot['t']+slot['d'])*960)
    part=route['notes']
    at=keyaudit.clock(raw[1])
    joint=max(x for x,y,m,k in raw[0] if k==2 and t<=x<part[0][1])
    settle=at(part[0][1])-at(joint)
    final=at(part[-1][1])-at(part[-1][0])
    assert settle>=150*960000 and final>=100*960000
    line=q['voicelines'][i]
    seen=line['heard41']
    assert seen['rank']==line['heard20']['voice']==route['rank']
    assert seen['family']==line['heard20']['family'] in (1,2,3)
    assert line['heard20']['activity']==2
    assert seen['steps']==route['steps']
    assert list(line['strikes'][seen['rank']])==[(m,x,y) for x,y,m in part]
    assert len(rows)-len(p['fingering']['assignments'])==previous['delta']
    earlier=lambda piece:[n for n in piece['fingering']['assignments'] if n['track']!=2 or n['tick']<t]
    assert earlier(q)==earlier(p)
    # Use the previous verified finish unmodified in the observation control.
    # Only the lower-bound arithmetic differs from R040 in this comparison.
    from importlib.util import module_from_spec,spec_from_file_location
    path=PLAYERS[0]/'r040/return40.py'
    assert digest(path)=='6a49ea21e5464f5c35724229416985dc3d4eb944b0b336c00c3b12eda70913a9'
    spec=spec_from_file_location('ordinary40',path)
    legacy=module_from_spec(spec)
    spec.loader.exec_module(legacy)
    with patch.object(listen41,'heard',return_value=None),patch.object(return40,'finish',legacy.finish):
        control=reader.chains(**r['cfg'])
    other=control['round024']
    assert other['return40']['route']['notes']==part
    reader.verified41(control)
    assert control['voicelines'][i]['heard20']['voice']==seen['earlier']['voice']
    assert control['voicelines'][i]['heard20']['family']==seen['earlier']['family']
    past=lambda x:[n for n in x['actions'] if n['hand']=='L' or n['i']<=i]
    assert past(q)==past(control)
    assert all(control[k]==q[k] for k in ('structure','bass','registration'))
    assert (previous['shift']!=route['shift'])==(other['sha256']!=previous['midi'])
    next_choice=lambda x:x['voicelines'][i+1]['choice20']
    a,b=map(next_choice,(q,control))
    return dict(result,slot=i,role=route['role'],rank=seen['rank'],family=seen['family'],shape=seen['shape'],
                previous=seen['earlier'],joint_ms=settle/960000,final_ms=final/960000,
                shift=route['shift'],adjust=route['shift']-previous['shift'],clock=other['sha256'],
                next_window=a['window']!=b['window'],next_signs=a['signs']!=b['signs'],
                next_lift=bool(a['lift']!=b['lift']),memory_midi=trace['sha256']!=other['sha256'])


def main():
    assert __debug__ and digest(PLAYERS[1].with_suffix('.zip'))==ARCHIVE
    old=prior.WORK/'installed.json'
    assert digest(old)==read(prior.HERE/'replay.json')['rows']
    inputs=list(zip(prior.tasks(),read(old),strict=True))
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(PLAYERS[1],)) as pool:
        for row in pool.map(check,inputs):
            rows.append(row)
            if len(rows)%32==0 or row['changed']:print(len(rows),row,flush=True)
    path=WORK/'observed41.json'
    path.write_text(json.dumps(rows,sort_keys=True)+'\n')
    changes=[r for r in rows if r['changed']]
    assert len(rows)==384 and len(changes)==17
    summary=dict(requests=len(rows),played=len(changes),adjusted=sum(bool(r['adjust']) for r in changes),
                 ranks=sum(r['rank']!=r['previous']['voice'] for r in changes),
                 families=sum(r['family']!=r['previous']['family'] for r in changes),
                 next_window=sum(r['next_window'] for r in changes),next_signs=sum(r['next_signs'] for r in changes),
                 next_lift=sum(r['next_lift'] for r in changes),memory_midi=sum(r['memory_midi'] for r in changes),
                 min_joint=min(r['joint_ms'] for r in changes),min_final=min(r['final_ms'] for r in changes))
    result=dict(archive=ARCHIVE,script=digest(Path(__file__)),rows=digest(path),summary=summary,changed=changes)
    (HERE/'comparison.json').write_text(json.dumps(result,indent=1)+'\n')
    print(summary)
if __name__=='__main__':main()

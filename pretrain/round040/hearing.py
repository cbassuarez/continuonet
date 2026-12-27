"""Paired causal test of the player's ornament memory at the recovered division."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import csv,json,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round040.replay import tasks,init,pair,digest,read,PLAYERS,ARCHIVE


def experiment():
    init(PLAYERS[1])
    import voice20,legacy06
    from r040 import return40 as f
    from r023.core import respond
    from r024.ledger24 import fingerprint
    segment=voice20.Player.segment
    def plain(r,i,*args):
        """The new head sees the accepted slot as unornamented. Earlier heads still hear all notes."""
        active=f._gesture.get()
        if active and i==active[0].slot:
            with patch.object(r,'contrast20',{**r.contrast20,i:'plain'}):
                return segment(r,i,*args)
        return segment(r,i,*args)
    def solve(g,route):
        try:
            q=f.replay(d['source'],p,d['packet'],respond,g,route)
            proof=f.finish(p,q,g,route)
        except (f.Decline,ValueError,AssertionError,legacy06.Rejected) as exc:
            return None,dict(reason=str(exc.args[0])[:100] if exc.args else 'native validation')
        return q,dict(sha256=q['round022']['sha256'],retimed=proof['retimed'],max_ms=proof['later_ms'])
    frozen={(r['file'],int(r['slot']),int(r['role'])):bool(int(r['free_adjacent']))
            for r in csv.DictReader((HERE/'intent/fixed.csv').open())}
    rows=[]
    for task in tasks():
        d=pair(task)
        p=d['final']
        if not p['round024']['ground28'].get('selected'):continue
        for g,route in f.proposals(d['source'],p,[]):
            i=g.slot
            row=dict(panel=d['panel'],index=d['index'],slot=i,role=route['role'],shift=route['shift'],
                     fixed=frozen.pop((task[0]['path'],i,route['role'])))
            rows.append(row)
            q,trial=solve(g,route)
            row.update(trial)
            if q is None:continue
            v=q['voicelines'][i]
            rank=route['rank']
            path=tuple(n[2] for n in route['notes'])
            row.update(rank=rank,voice20=v['heard20']['voice'],family20=v['heard20']['family'],
                       agreement13=any(r['rank']==rank and tuple(r['keys'])==path for r in v['heard13']))
            with patch.object(voice20.Player,'segment',plain):
                b,ctrl=solve(g,route)
            row['control']=ctrl
            if b is None:continue
            # A valid intervention must preserve the entire recovered phrase
            # through the observation. Do not credit other primary choices.
            earlier=lambda x:[n for n in x['actions'] if n['i']<=i or n['hand']=='L']
            rows_before=lambda x:[n for n in x['fingering']['assignments'] if n['tick']<g.z or n['hand']=='L']
            assert earlier(q)==earlier(b) and rows_before(q)==rows_before(b)
            assert fingerprint(q['voicelines'][:i+1])==fingerprint(b['voicelines'][:i+1])
            windows=[]
            for a,c in zip(q['voicelines'][i+1:],b['voicelines'][i+1:],strict=True):
                actual,hidden=[line.get('choice20') for line in (a,c)]
                if not actual or not hidden:continue
                windows.append(dict(slot=a['slot'],effect=max(abs(x-y) for x,y in
                                zip(actual['window'],hidden['window'],strict=True)),
                                signs=actual['signs']!=hidden['signs'],lift=actual['lift']!=hidden['lift']))
            ctrl.update(windows=windows,keys=trial['sha256']!=ctrl['sha256'])
    assert len(rows)==67 and not frozen
    passed=[r for r in rows if 'sha256' in r]
    matched=[r['control'] for r in passed if 'windows' in r['control']]
    immediate=[c['windows'][0] for c in matched if c['windows']]
    totals=dict(offers=len(rows),played=len(passed),declined=Counter(r['reason'] for r in rows if 'reason' in r),
                fixed=sum(r['fixed'] for r in rows),both=sum(r['fixed'] for r in passed),
                exact=sum(not r['shift'] for r in passed),heard13=sum(r['agreement13'] for r in passed),
                matching_rank20=sum(r['rank']==r['voice20'] for r in passed),
                controlled=len(matched),next_window=sum(bool(c['effect']) for c in immediate),
                next_lift=sum(c['lift'] for c in immediate),next_signs=sum(c['signs'] for c in immediate),
                later_keys=sum(c['keys'] for c in matched))
    (HERE/'hearing.json').write_text(json.dumps(dict(archive=ARCHIVE,method=digest(Path(__file__)),
           fixed=digest(HERE/'intent/fixed.csv'),summary=totals,rows=rows),indent=1,default=lambda x:x.item())+'\n')
    print(totals)

if __name__=='__main__':experiment()

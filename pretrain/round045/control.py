"""Hold the source, hand and two-proposal budget fixed while changing only the finger order."""
import sys,json
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagnose import init,cases,D,L
from inventory import sha

def brief(p):
    from r024.ledger24 import fingerprint
    trace=p['round024']
    return dict(midi=trace['sha256'],hands=fingerprint(p['fingering']['assignments']),
                proposal=trace.get('turn45'),physical=len(p['fingering']['assignments']))

def once(job):
    import reader
    from r045 import turn45 as t,fingers45 as f
    from r038.answer38 import ticks,contact
    panel,index,cfg=job
    trial=[]
    native=t.fit
    def control(mode):
        def hand(p,raw,g,route):
            h=g.moving[route['role']]
            host,=[r for r in p['fingering']['assignments'] if contact(r)==(*ticks(h),h['m'],2)]
            k=host['finger']
            a=k+route['steps'][1]
            def order(notes,*args):
                if mode=='adjacent':
                    if 1<=a<=5:yield k,a,k
                    return
                up=notes[1][2]>notes[0][2]
                def easy(x):
                    u,v,w=x
                    return abs(u-k)+abs(w-k),abs(u-v)+abs(v-w),u!=w,x
                for path in sorted((tuple(f.orient(u,up) for u in row) for row in f.PATHS),key=easy):
                    yield path
            with patch.object(f,'choices',order):return native(p,raw,g,route)
        return hand
    plan=t.plan
    def measure(base,p):
        a=brief(p)
        result={}
        for mode in ['adjacent','ordered']:
            with patch.object(t,'fit',control(mode)):
                value=plan(base,p)
                reader.verified45(value)
                result[mode]=brief(value)
        q=plan(base,p)
        assert a==brief(p)
        trial.append(dict(reference=a,trained=brief(q),**result))
        return q
    with patch.object(t,'plan',measure):q=reader.chains(**cfg)
    reader.verified45(q)
    actual=brief(q)
    same=[r for r in trial if r['trained']==actual]
    if actual['proposal']:assert same
    return dict(panel=panel,index=index,final=actual,attempts=len(trial),selected=same[-1] if same else None)

def summarize(rows):
    result=Counter()
    result['n']=len(rows)
    for row in rows:
        z=row['selected']
        if not z:continue
        result['tested']+=1
        for arm in ('trained','ordered','adjacent'):
            turn=z[arm]['proposal']
            if not turn:continue
            assert z[arm]['physical']==z['reference']['physical']+2
            result[arm]+=1
            result[arm+'_first']+=turn['choice']==0
            result[arm+'_change_finger']+=turn['fingers'][2]!=turn['fingers'][0]
            result[arm+'_same_midi']+=z[arm]['midi']==z['trained']['midi']
            result[arm+'_same_hand']+=z[arm]['hands']==z['trained']['hands']
    return result
if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    fresh=len(sys.argv)>2
    if fresh:
        jobs=[('transfer',i,u['cfg']) for i,u in enumerate(json.loads((D/'transfer/panel.json').read_bytes()))]
    else:jobs=list(cases())
    name='transfer-control' if fresh else 'control'
    path=L/(name+'.jsonl')
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        with path.open('w') as out:
            for row in pool.map(once,jobs):print(json.dumps(row,default=lambda x:x.item()),file=out,flush=True)
    rows=list(map(json.loads,path.read_text().splitlines()))
    report=dict(archive=sha(player.with_suffix('.zip').read_bytes()),source=sha(path.read_bytes()),
                counts=summarize(rows),changes=[r for r in rows if r['final']['proposal']])
    if not fresh:
        before=list(map(json.loads,(L/'pilot-player-31271a8e5b3d.jsonl').read_text().splitlines()))
        locked=list(map(json.loads,(L/('pilot-'+player.name+'.jsonl')).read_text().splitlines()))
        for a,b,c in zip(before,locked,rows,strict=True):
            assert a['label']==b['label']==c['panel'] and a['index']==b['index']==c['index']
            assert b['midi']==c['final']['midi'] and b['plan']==c['final']['proposal']
        report['resampling']=dict(played=len(before),deliveries=sum(bool(t['plan']) for t in before),
            rejected=Counter(tuple(e) for t in before for e in t['errs']).most_common())
    (D/(name+'.json')).write_text(json.dumps(report,indent=1)+'\n')
    print(report['counts'])

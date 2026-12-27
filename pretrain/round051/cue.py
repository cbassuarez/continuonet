"""Can a performed gesture change just the earlier observation in transfer job 53?"""
from pathlib import Path
import sys,json,os
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def play(player):
    a,b=json.loads((D/'transfer/panel.json').read_bytes())[53]['jobs']
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r024.strokes import strokes24
    from r042 import memory42 as m
    from r024.ledger24 import fingerprint
    result={}
    for mode in [None,*strokes24.MODES]:
        x=dict(a,continuation=dict(keep=12))
        if mode:x.update(stroke=dict(mode=mode,event=4))
        p=reader.chains(**x)
        assert reader.verified51(p)
        hand=p['round024']['join29']['after']
        log=p.get('strokes24',{})
        obs=hand['body']['history30']
        if not mode:prior=obs
        changed=[i for i,(u,v) in enumerate(zip(obs,prior,strict=True)) if u!=v]
        row=dict(status=log.get('status'),reason=log.get('reason'),changed=changed,earlier=obs[4]['x'][0])
        if not mode or changed:
            q=reader.chains(**dict(b,continuation=dict(after=hand)))
            data=reader.verified51(q)
            assert keyaudit.scan(*keyaudit.decode(data))['passed']
            assert substitution15.verify(*keyaudit.decode(data),q['fingering']['assignments'])
            row.update(decision=q['round024'].get('memory42'),pitches=m.witness(q,keyaudit.decode(data),4)[1])
        print(mode,row,flush=True)
        result[mode or 'original']=row
    (D/'cue.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':play(Path(sys.argv[1]).resolve())

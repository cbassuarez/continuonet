"""Fixed-prefix regression panel, including the earlier cut through a held E."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical.panel import configs
from takes import CHANGE


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,play,voice11,voice15,grips04,keyaudit,substitution15
    from r024.physical.physical24 import analyze,guard
    from r024.bank import turn24
    from r024.strokes import strokes24
    rows=[]
    def inspect(cfg):
        q=reader.chains(**cfg)
        data=reader.verified24(q)
        decoded=keyaudit.decode(data)
        assert substitution15.verify(*decoded,q['fingering']['assignments'])
        return q,sha256(data).hexdigest(),analyze(q,decoded,clauses=(4,))
    def test(name,cfg,arm):
        p,first,old=inspect(dict(cfg,study=dict(mode='near',event=4)))
        q,last,new=inspect(dict(cfg,study=dict(mode=arm,event=4)))
        audit=q['round024']['details']
        result=guard(old,new,4,strict=True)
        assert result['passed'] and result['same_fingers']
        row=audit['attempts'][arm]
        check=row['guard']
        assert bool(first!=last)==check['passed']
        rows.append(dict(exercise=name,seed=cfg['seed'],mode=arm,instrument=cfg['instrument'],
                    outcome=audit['selected'],restored=check.get('restored',[]),
                    errors=check['errors'],source=first,selected=last))
        return check
    for panel,name,mode,cfg in configs():
        if panel!='clause':
            continue
        which=(name,cfg['seed'])
        if which==('C',3) and mode=='breath' and cfg['instrument']=='harpsichord':
            check=test(name,cfg,mode)
            assert 'held_key' in check['errors'] and not check['passed']
        if mode=='shift' and which in (('G',24014),('G',24017),('Bb',24014)):
            check=test(name,cfg,mode)
            assert check['passed']==(cfg['seed']==24017 or (name=='Bb' and cfg['instrument']=='harpsichord'))
    assert len(rows)==7
    for arm in ('shift','thin'):
        check=test('C to D minor',dict(text=CHANGE,meter=4,key='C',seed=24032,bpm=80,
                    timing='micro',instrument='organ',florid=1),arm)
        assert check['restored']==[15] and check['passed']
    cfg=dict(text=CHANGE,meter=4,key='C',seed=24034,bpm=80,timing='micro',florid=0,clauses=[4])
    q=reader.chains(**cfg)
    decision=q['round024']['phrasing'][0]
    assert set(decision['conditional'])=={'near','shift','thin','breath'}
    assert abs(sum(decision['conditional'].values())-1)<1.e-12
    assert decision['attempts']['thin']['sound']['joint']=='thin_breath'
    assert decision['attempts']['breath']['sound']['joint']=='full_breath'
    # The previous hearing changed even when a later attack was identical.
    def hooks():
        return (play.perform,voice11.Player.prepare,voice11.Player.ending,voice15.Player.prepare,grips04.choose)
    before=hooks()
    from r024 import arrival24
    class Interrupted(Exception):
        pass
    def interrupt(*args,**kw):
        raise Interrupted
    from check_arrival import config
    cue=config('Cm','V',24378,1)
    with patch.object(arrival24,'verify',interrupt):
        try:
            reader.chains(**cue)
        except Interrupted:
            pass
        else:
            raise AssertionError('Skipped the arrival guard')
    assert hooks()==before
    unmarked=reader.chains(**cue)
    assert unmarked['round024']['arrival24'].get('selected')
    for invalid in ([0],[4,4],[100],[-1],[False]):
        try:
            reader.chains(**dict(cfg,clauses=invalid))
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)
    p=reader.chains(text='C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2',key='C',meter=4,bpm=70,seed=813,pince={})
    for fn in (strokes24.apply,turn24.apply):
        try:
            fn(p)
        except ValueError:
            pass
        else:
            raise AssertionError('Corrupted the ornament audit')
    p=reader.chains(text='C3 D3 E3 F3 | G3 A3 G3*2 | C3*4',key='C',meter=4,bpm=82,seed=24934,
                    stroke=dict(mode='passing'))
    assert p['strokes24']['applied']
    assert set(str(n['m']) for n in p['actions'])<=set(map(str,p['temperament']['target_hz']))
    (HERE/'fixed.json').write_text(json.dumps(dict(model=player.name,rows=rows,
        conditional=decision['conditional'],variants={k:r['sound'] for k,r in decision['attempts'].items()},
        hook_restoration=True,double_processing_rejected=True,tuning=True),indent=2)+'\n')
    print('fixed',len(rows),decision['conditional'])


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())

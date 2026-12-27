"""Explicit negative controls where the reader must also emit the whole hand."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import check,panel,LOCAL,PLAYER,variant,fp
check()
name=sys.argv[1]
os.chdir(PLAYER if name=='old' else LOCAL/name)
sys.path.insert(0,os.getcwd())
import reader
from r029 import join29
report={}
for i in (14,15,4,5):
    cfg=variant(i,'V','same')
    for tag,opts in [('pass',dict(study=dict(mode='cadence',landings={6:'pass'}))),
              ('reference',dict(study=dict(mode='reference'))),('skip',dict(anticipate=False))]:
        key=f'{i}-{tag}'
        try:p=reader.chains(**cfg,**opts,continuation={})
        except ValueError as err:r=dict(error=str(err)[:260])
        else:
            trace=p['round024']
            hand=trace['join29']
            assert join29.contact29._valid(hand['after']['body']['physical'])
            r=dict(midi=reader.performance(p)['midi'],hand=hand['after']['digest'],mode=hand['mode'],
               expected=sorted(join29.sevenths(p,None)),marks=sorted(r['slot'] for r in trace['details'].get('approaches',())))
        report[key]=r
        print(key,r.get('midi','error')[:12],r.get('mode'),r.get('expected'),r.get('marks'),flush=True)
(LOCAL/(name+'-overrides.json')).write_text(json.dumps(report,indent=1)+'\n')

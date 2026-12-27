"""Use the unchanged R035 inspection and planning experiments, retaining all failures."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys,traceback,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import panel

def trial(req):
    try:
        return panel.run(req)
    except Exception:
        i,r=req
        return dict(index=i,design=r['design'],degree=r['degree'],instrument=r['cfg']['instrument'],
                    failure=traceback.format_exc())

def main():
    file=panel.h.replay.file
    assert file(HERE/'panel.json')=='9b33154f27121ba284a8898546abf90b8acab0512e07e37d6d650c178c659651'
    assert file(HERE/'PLAN.md')=='b9b54725f5593b43b0dff1c8a0de1c9eab8c71a05287b6b20d0dc38b3b7bc6c7'
    pins=json.loads((HERE.parent/'panel.json').read_bytes())['pins']
    for name,value in pins.items():
        if name=='frozen.json':continue
        path=panel.h.PLAYER.with_suffix('.zip') if name.endswith('.zip') else HERE.parent/name
        assert file(path)==value
    inputs=json.loads((HERE/'panel.json').read_bytes())
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=panel.init) as pool:
        for r in pool.map(trial,enumerate(inputs)):
            rows.append(r)
            if 'failure' in r:print('failure at',r['index'],r['failure'][-250:],flush=True)
            if len(rows)%12==0:print('replayed',len(rows),flush=True)
    doc=dict(pins={name:file(HERE/name) for name in ['panel.json','freeze.py','PLAN.md','run.py','../panel.json']},
             results=rows)
    (HERE/'results.json').write_text(json.dumps(doc,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()

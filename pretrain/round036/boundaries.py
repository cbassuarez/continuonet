"""A later ordinary solution takes priority. A failed earlier proof cannot escape as a reading."""
from pathlib import Path
from unittest.mock import patch
import json,sys,os
HERE=Path(__file__).resolve().parent

def check(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    from r036 import prepare36
    from r028 import ground28
    notes=[dict(cycle=0,local=k,event=k,t=k*1.5,part=0) for k in range(4)]
    def boundary(i,vals=None):
        return prepare36.boundary(dict(structure=vals or notes),i)
    assert boundary(0) is boundary(1) is None
    assert boundary(2)==1440
    for wrong in (dict(part=1),dict(local=0),dict(event=0),dict(cycle=1)):
        assert boundary(2,[notes[0],dict(notes[1],**wrong),*notes[2:]]) is None
    try:
        with prepare36.streaming():
            assert boundary(2) is None
            with prepare36.streaming():assert boundary(2) is None
            assert boundary(2) is None
            raise LookupError
    except LookupError:pass
    assert boundary(2)==1440
    frozen=json.loads((HERE.parent/'round028/frozen.json').read_bytes())['test']
    inputs=json.loads((HERE.parent/'round035/panel.json').read_bytes())['results']
    q=frozen[24]['cfg']
    native=ground28.prove
    log=[]
    def tracked(base,trial,start,omit):
        log.append([start,sorted(omit)])
        return native(base,trial,start,omit)
    with patch.object(ground28,'prove',tracked):
        improved=reader.chains(**q)
    assert [v[0] for v in log]==[2880,2880,2880,1440]
    assert improved['round024']['sha256']==inputs[24]['earlier']['midi']
    saved=log.copy()
    log.clear()
    def refused(base,trial,start,omit):
        if start!=2880:
            log.append([start,sorted(omit)])
            raise ValueError('No verified extension')
        return tracked(base,trial,start,omit)
    with patch.object(ground28,'prove',refused):
        unchanged=reader.chains(**q)
    assert [v[0] for v in log]==[2880]*3+[1440]*3
    assert not unchanged['round024']['ground28']['selected']
    assert unchanged['round024']['sha256']==inputs[24]['base']['midi']
    assert reader.verified36(reader.chains(**q))==reader.verified36(improved)
    wins=[]
    def unused(*args):raise RuntimeError('Unnecessary rescue after an ordinary winner')
    with patch.object(prepare36,'rescue',unused):
        for r in inputs:
            if r['base']['correct']!=len(r['base']['joins']):continue
            p=reader.chains(**frozen[r['index']]['cfg'])
            decision=p['round024'].get('ground28',{})
            if decision.get('selected') and decision['refusals']:
                assert p['round024']['sha256']==r['base']['midi'] and not decision.get('earlier')
                wins.append(dict(index=r['index'],refusals=decision['refusals'],midi=r['base']['midi']))
                break
    print('attempts',saved,'failed',log,'strict later win',wins,flush=True)
    assert wins
    (HERE/'boundaries.json').write_text(json.dumps(dict(autonomous=saved,forced_declines=log,ordinary=wins),indent=1)+'\n')
if __name__=='__main__':check(Path(sys.argv[1]).resolve())

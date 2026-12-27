"""Recover actual sampler inputs for every sounded case in the fixed R047 transfer."""
from pathlib import Path
import json,sys,os
from hashlib import sha256
D=Path(__file__).resolve().parent.parent
L=D.parents[1]/'local/round047'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
def load(f):return json.loads(f.read_bytes())
def export(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    reference=load(L/'transfer'/(player.name+'.json'))
    assert reference['archive']==sha256(player.with_suffix('.zip').read_bytes()).hexdigest()
    inputs=[]
    for x,job in zip(reference['records'],load(D/'transfer/panel.json'),strict=True):
        if x['request']['status']!='explicit':continue
        e=job['event']
        row=dict(id='external-'+str(x['index']),event=e,degree=job['degree'])
        for key,kw in [('plain',{}),('request',dict(pince=dict(event=e)))]:
            p=reader.chains(**job['cfg'],**kw)
            assert sha256(reader.verified47(p)).hexdigest()==x[key]['midi']
            notes=p['actions']
            following,=[j for j,r in enumerate(notes) if r['event']==e+1 and r['bass']]
            parts=[j for j,r in enumerate(notes) if r['event']==e and r['hand']=='L']
            line=[s['b'] for s in p['structure'] if s['cycle']==0]
            row['shape']=[(m-line[0])%12 for m in line]
            row[key]=dict(reading(p),following=following,parts=parts)
        inputs.append(row)
    assert len(inputs)==3
    (L/'acoustic/external.json').write_text(json.dumps(inputs)+'\n')
if __name__=='__main__':export(Path(sys.argv[1]).resolve())

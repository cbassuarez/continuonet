"""Build R137 from the pinned R136 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round136/player-b35d0c9d45a2.zip'
PIN='73294b14704d9afa40cba9ce8e62f9a106c95f548690550072740f3430f7d81f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r136/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r137').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R136','ContinuoNet R137'),('def round136(','def round137('),
        (' = round136\n',' = round136 = round137\n'),
        ('verified23 = verified136 =','verified23 = verified137 = verified136 ='),("model='R136'","model='R137'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R136'","trace['model']!='R137'")
    edit(st,'untreated R136 reference','untreated R137 reference')
    (p/'r137/arrive137.py').write_bytes((D/'arrive137.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from r136 import preview136','from r136 import preview136\nfrom r137 import arrive137')
    edit(bridge,'            if resolve==4:debt135.connect(p,state,protect,layout)',
         """            if isinstance(resolve,arrive137.Choice):resolve.apply(p,state,protect,exact,posterior)
            elif resolve==4:debt135.connect(p,state,protect,layout)""")
    edit(bridge,"                            lead130.offer(pending,state,value,continuation.get('keep'),",
         """                            failed.add(tuple(value['structure'][0]['voicing']))
                            if not isinstance(resolve,arrive137.Choice):
                                lead130.offer(pending,state,value,continuation.get('keep'),""")
    edit(bridge,'                for mode,pinned,extended,resolve,shift in lead130.trials(paths,pending):',
         """                failed=set()
                options=lead130.trials(paths,pending)
                for mode,pinned,extended,resolve,shift in arrive137.trials(
                        options,state,first,continuation.get('keep'),failed):""")
    edit(bridge,"                    if resolve==4:result['debt135']=debt135.confirm(value,state,result)",
         """                    if resolve==4:result['debt135']=debt135.confirm(value,state,result)
                    if isinstance(resolve,arrive137.Choice):
                        require(resolve.log and resolve.log['grip']==list(value['structure'][0]['voicing']),
                                'Alternate first grip changed')
                        result['grip137']=resolve.log""")
    doc=p/'README.md'
    doc.write_text("# R137 · Rank alternative grips using the fingers that just released.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'137')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r137/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

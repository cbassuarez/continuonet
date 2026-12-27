"""Build R127 from the pinned R126 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round126/player-cca4d5d2cf41.zip'
PIN='e332ba1d424685c364c3489cdd40ce1538d21a3e28667426268bc0b45fcfec6b'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r126/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r127').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R126','ContinuoNet R127'),('def round126(','def round127('),
        (' = round126\n',' = round126 = round127\n'),
        ('verified23 = verified126 =','verified23 = verified127 = verified126 ='),("model='R126'","model='R127'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R126'","trace['model']!='R127'")
    edit(st,'untreated R126 reference','untreated R127 reference')
    for name in ('space127.py','listen127.py'):
        (p/'r127'/name).write_bytes((D/name).read_bytes())
    a=p/'r122/speak122.py'
    edit(a,'from r126 import touch126,timing126','from r126 import touch126,timing126\nfrom r127 import space127')
    edit(a,'or i in p.deny15 or intent83.prior(i)',
           'or (i in p.deny15 and not space127.allowed(p,i))or intent83.prior(i)')
    edit(a,"if (e.organ or row.get('simplified') or row.get('action')!='base' or",
           "if (e.organ or (row.get('simplified')and not space127.allowed(p,i))or row.get('action')!='base' or")
    edit(p/'voice15.py',"""        if check['passed']:
            if replay is not None:""","""        if check['passed']:
            if closing and replay is None:
                from r127 import space127
                rescue=space127.retry(run,args,config,result,problems)
                if rescue is not None:
                    result,check=rescue
                    kb=result[0]
            if replay is not None:""")
    timer=p/'r126/timing126.py'
    edit(timer,'        for k,z,delay,shifted,jitter in options:',"""        selected=-1
        for index,(k,z,delay,shifted,jitter)in enumerate(options):""")
    edit(timer,'                score=weight;new=z;offset=delay;choice=(k,shifted)',
               '                score=weight;new=z;offset=delay;choice=(k,shifted);selected=index')
    edit(timer,'            before=round(float(probs[y])/mass,6),after=round(float(probs[new])/mass,6)))',
              """            selected=selected,options=[(z,abs(kb.sec(d)),j)for _,z,d,_,j in options],
            before=round(float(probs[y])/mass,6),after=round(float(probs[new])/mass,6)))""")
    edit(p/'r048/upper48.py',"""    def check(q):
        certify(p,q,request,projection)""","""    def check(q):
        from r127 import listen127
        listen127.confirm(q,strokes24._need)
        certify(p,q,request,projection)""")
    doc=p/'README.md'
    doc.write_text("# R127 · Revisit the reduced grip and listen again after a proposed spread.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'127')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r127/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

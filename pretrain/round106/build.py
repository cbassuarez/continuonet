"""Build R106 from the pinned R104 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round104/player-f20b41736a6d.zip'
PIN='90e9c42a1b2ecbf8754ed85eab956a322c898eafb0e5ceef9fafab15e96f3c0b'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r104/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r106').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R104','ContinuoNet R106'),('def round104(','def round106('),
        (' = round104\n',' = round104 = round106\n'),
        ('verified23 = verified104 =','verified23 = verified106 = verified104 ='),("model='R104'","model='R106'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R104'","trace['model']!='R106'")
    edit(st,'untreated R104 reference','untreated R106 reference')
    from textwrap import indent
    for name in ('form106','section106'):
        (p/'r106'/(name+'.py')).write_bytes((D/(name+'.py')).read_bytes())
    path=p/'r054/flow54.py'
    text=path.read_text()
    start=text.index("    request,_=intent.get()")
    stop=text.index("    onset,carry=",start)
    # Query exactly the same admission rules for planning and execution.
    gates=text[text.index("    if (s.part",start):text.index("    previous=",start)]
    grip=text[text.index("    keys=e.path[i]",start):stop]
    edit(path,text[start:stop],"""    request,_=intent.get()
    if quiet or i+1>=len(p.env.sl):return
    e,kb=p.env,p.kb
    s=e.sl[i]
    j=s.event
    from r106 import section106
    request=section106.locate(request,j)
    if request and request['mode']=='elide':return
"""+gates+grip+"""    p.log[-1]['open106']=True
    if not request:return
    start=request['event']
    if not start<=j<start+request['count']:return
    previous=p.log[-2].get('flow54') if j>start and len(p.log)>1 else None
    if j>start and not previous:return
""")
    path=p/'r054/perform54.py'
    edit(path,'from . import flow54,ending54,closing54','from . import flow54,ending54,closing54\nfrom r106 import section106')
    text=path.read_text()
    block=text[text.index('        events=range(flow'):text.index('    if ending:\n',text.index('        events=range(flow'))]
    verify=block.replace("            if not part:continue","            if not part or s['event'] not in events:continue").replace("marks['roll']=dict(","return dict(")
    edit(path,block,"""        def one(flow):
"""+indent(verify,'    ')+"""        sections=section106.portions(flow)
        played=[one(s)for s in sections]
        offered=sum(s['count']for s in sections)
        require(sum(bool(v.get('flow54'))for v in p['voicelines'])==offered,'unplanned roll')
        marks['roll']=section106.aggregate(flow,played)
""")
    edit(path,"        bridge='neighbor' if u<.035 else 'repeat' if u<.069 else None\n","")
    edit(path,"or (not forced and ending is None and base['instrument']=='harpsichord' and u<.18):",
        "or (not forced and ending is None and base['instrument']=='harpsichord'):")
    edit(path,"roll=next(spans(base,stroke or dict(mode=kind,bridge=bridge),limit or n,forced),None)",
        """roll=(next(spans(base,stroke,limit or n,True),None) if forced else
              section106.choose(base,request,u,v,w,kind))""")
    edit(path,"                    attempts.append((flow,last))","""                    if flow and 'bridgeAt106'in flow:
                        attempts.append((flow,last))
                        flow=dict(flow,bridge=None)
                        del flow['bridgeAt106']
                    attempts.append((flow,last))""")
    # A written destination in the space between two spans is just as binding
    # as the one after them. Protect and check the intervening fingers.
    edit(p/'r055/guard55.py','if v.get(\'prior\') and (isolated or j<start or j>stop):',
        """outside=not any(a<=j<=b for a,b in flow.get('runs106',[(start,stop)]))
        if v.get('prior') and (isolated or outside):""")
    edit(p/'r063/landing63.py',"if i not in held and s['event']>stop and v.get('prior'):",
        """between=('runs106'in flow and s['event']>=flow['event'] and
                     not any(a<=s['event']<=b for a,b in flow['runs106']))
            if i not in held and (s['event']>stop or between) and v.get('prior'):""")
    edit(p/'r071/respond71.py','return traces72.commit(bass104.offer(p,kw),memory._state.get())',
        """from r106 import form106
                    return form106.commit(traces72.commit(bass104.offer(p,kw),memory._state.get()),kw)""")
    edit(p/'r029/join29.py',"    state=prior['body']\n    try:","""    state=prior['body']
    from r106 import form106
    if type(state)is dict:form106.validate(state)
    try:""")
    doc=p/'README.md'
    doc.write_text("# R106 · Sectional free figures and a short history of completed statement textures.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'106')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r106/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

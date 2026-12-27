"""Share the seventh planner on complete scores, with or without hand transport."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='4017f725191dc6b4c4c6f5b03cb23b09becde88aebfc262e3c32e0edeecf95d6'
PARENT=ROOT/'local/round042/player-9dbbd899f0ff.zip'
WORK=ROOT/'local/round043'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R042')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r042/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r043'
    folder.mkdir()
    shutil.copyfile(HERE/'rehearse43.py',folder/'rehearse43.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R042','ContinuoNet R043')
    edit(reader,'def round042(','def round043(')
    edit(reader,'round041 = round042','round041 = round042 = round043')
    edit(reader,'verified42 = verified41','verified43 = verified42 = verified41')
    edit(reader,"model='R042'","model='R043'")
    edit(reader,'from r042 import memory42','from r042 import memory42\nfrom r043 import rehearse43')
    edit(reader,'@memory42.ordinary(_LOCK)','@rehearse43.classify\n@memory42.ordinary(_LOCK)')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R042'","trace['model']!='R043'")
    edit(stroke,'untreated R042 reference','untreated R043 reference')
    mem=player/'r042/memory42.py'
    edit(mem,"""            if (kw.get('projection') is not None or kw.get('clauses') or kw.get('breath')
                    or not kw.get('anticipate',True) or any(kw.get(k) is not None for k in
                        ('study','stroke','remember','pince','repeat','opening','upper','answer'))
                    or (cont is not None and (type(cont) is not dict or 'recall' in cont))):""",
         """            from r043 import rehearse43
            if not rehearse43.ordinary(kw):""")
    join=player/'r029/join29.py'
    edit(join,"""            if continuation is None:
                require(projection is None,'A projection requires an emitted schedule')
                with commit31.window(None,None):
                    return read(*args,**kw)""",
         """            from contextlib import nullcontext
            from r043 import rehearse43
            whole=rehearse43.fresh()
            standalone=continuation is None
            if standalone:
                require(projection is None,'A projection requires an emitted schedule')
                if not whole:
                    with commit31.window(None,None):
                        return read(*args,**kw)
                continuation={}""")
    edit(join,'with lock,commit31.window(continuation,projection),prepare36.streaming():',
        '''scope36=nullcontext() if whole else prepare36.streaming()
            with lock,commit31.window(continuation,projection),scope36:''')
    edit(join,"                if projection is not None and required:",'''                rehearse=False
                if whole and required and 'ground28' in first['round024']:
                    try:
                        complete(first,required,first['fingering']['assignments'])
                    except ValueError:
                        rehearse=True
                if standalone and not rehearse:
                    return first
                if projection is not None and required:''')
    edit(join,"                            scope.enter_context(reserve(required))",
        """                            if pinned:
                                scope.enter_context(ground28.schedule(first,required))
                            else:
                                scope.enter_context(reserve(required))""")
    edit(join,"                for mode in modes:",'''                jobs=[(mode,False) for mode in modes]
                if rehearse:
                    jobs=[('ordinary',False)]+[(mode,flag) for flag in (True,False) for mode in modes[1:]]
                for mode,pinned in jobs:''')
    edit(join,"                        p,outcome=attempt(mode)","""                        p,outcome=attempt(mode)
                        if rehearse:
                            flags=rehearse43.compare(first,p,required,pinned)""")
    edit(join,"                        refusals.append(dict(mode=mode,reason=str(err)[:180]))",
        """                        refusals.append(dict(mode=mode,reason=str(err)[:180],
                                             **(dict(pinned=pinned) if rehearse else {})))""")
    edit(join,"                    trace['join29']=dict(outcome,mode=mode,original=base,refusals=refusals)",
        """                    if rehearse:
                        trace['rehearsal43']=dict(reference=base,mode=mode,pinned=pinned,
                            slots=sorted(required),refusals=refusals,**flags)
                    if not standalone:
                        trace['join29']=dict(outcome,mode=mode,original=base,refusals=refusals)""")
    edit(join,"            raise decline('No verified reading',[dict(stage='continued hand',attempts=refusals)])",
        """            if standalone:
                trace=first['round024']
                trace['rehearsal43']=dict(reference=base,mode='unresolved',slots=sorted(required),refusals=refusals)
                trace['evidence']=evidence(first)
                return first
            raise decline('No verified reading',[dict(stage='continued hand',attempts=refusals)])""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'043'))

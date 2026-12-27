"""Build the single R068 reader from the sealed R067 parent and free closing parts."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round067/player-a04787bee893.zip'
PIN='667b3305a56962927857010b8697a4f0e87d8026b20a12e891105fcee1289929'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b

def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r067/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r068'
    dest.mkdir()
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R067','ContinuoNet R068'),('def round067(','def round068('),
        ('round066 = round067','round066 = round067 = round068'),
        ('verified67 = verified66','verified68 = verified67 = verified66'),("model='R067'","model='R068'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R067'","trace['model']!='R068'")
    edit(st,'untreated R067 reference','untreated R068 reference')
    shutil.copyfile(D/'tie68.py',dest/'tie68.py')
    end=p/'r054/ending54.py'
    edit(end,'    rank=2',"""    from r068 import tie68
    free=tie68.choose(grip,fresh,held,mode)
    rank=grip.index(free[-1]) if free else 2""")
    edit(end,'aux<=grip[1] or aux>min(84,grip[0]+12)',
        'aux<=grip[rank-1] or (rank==1 and aux>=grip[2]) or aux>min(84,grip[0]+12)')
    edit(end,"if mode=='combined' and len(fresh)!=3:continue",
             "if mode=='combined' and len(fresh)!=3 and not free:continue")
    edit(end,'performance=free59.finish(p,i,mode,space,grip,aux)',
        'performance=free59.finish(p,i,mode,space,free or grip,aux)')
    edit(end,'            return trial',"""            if free:
                flow54.adjusted.get().add(i)
                p.log[-1]['ending54']['tie68']=dict(steady=held[0]['m'],moving=free)
            return trial""")
    pace=p/'r059/free59.py'
    edit(pace,'    else:\n        # Settle the lower fingers',"""    elif len(grip)==2:
        from r068 import tie68
        seq,gaps=tie68.sweep(p.env.seed,i,grip,space,curve,oscillate)
        seq+=[aux,principal,aux,principal]
    else:
        # Settle the lower fingers""")
    perf=p/'r054/perform54.py'
    edit(perf,"        fixed=v.get('fixedLower67')","""        from r068 import tie68
        tie68.verify(s,r,ns,ms)
        fixed=v.get('fixedLower67')""")
    edit(perf,"if roll and close and not explicit:plans.extend([(roll,None),(None,close)])",
        """if roll and close:
                        plans.append((roll,None))
                        if not explicit:plans.append((None,close))""")
    edit(perf,'                supported=None\n                while attempts:',
        '                supported=selected=None\n                while attempts:')
    edit(perf,'if supported is None:supported=q,details','if supported is None:supported=q,details,flow')
    edit(perf,'                        result=q\n','                        result,selected=q,flow\n')
    edit(perf,'                if supported is not None:result,details=supported',"""                if supported is not None:result,details,selected=supported
                # An upper tie belongs to the chosen approach. Complete that
                # gesture only with the remaining fingers of this exact grip.
                from r068 import tie68
                if plans and (not rolling or selected):
                    for last,grip in tie68.proposals(result,details,close,explicit):
                        try:
                            with flow54.plan(selected,last),landing63.plan(base,selected,request),tie68.retain(grip):
                                q=read(*args,**kw)
                            require(q['voicelines'][-1].get('ending54',{}).get('tie68'),'no free closing part')
                            marks=verify(base,q,selected,last,request,result if selected else None)
                            require(all(marks.get(k)==details.get(k)for k in ('roll','link')),'displaced earlier roll')
                        except (ValueError,AssertionError) as exc:
                            reason.append(str(exc)[:110])
                        else:
                            result,details=q,marks
                            break
                if explicit and close and not details.get('ending'):
                    result,details=base,{}""")
    note=p/'README.md'
    note.write_text('# R068 · Ornaments against a held key\n\nOne reader. Keep the held voice all the way through the chosen closing gesture. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'068')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r068/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

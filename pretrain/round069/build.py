"""Pin R068 and extend the existing hand and gesture planners."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round068/player-2895d3e4fd89.zip'
PIN='e5711265ce40d1444d20320bca915ecbe4c57a4d72a8eb1dd93c97157d14cb95'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r068/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r069'
    dest.mkdir()
    for module in ['brush69.py','meet69.py','plan69.py']:shutil.copyfile(D/module,dest/module)
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R068','ContinuoNet R069'),('def round068(','def round069('),
        ('round067 = round068','round067 = round068 = round069'),
        ('verified68 = verified67','verified69 = verified68 = verified67'),("model='R068'","model='R069'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R068'","trace['model']!='R069'")
    edit(st,'untreated R068 reference','untreated R069 reference')
    edit(p/'play.py','        kb.commit(landing63.place(kb.right,i,shaped),i,end)',"""        from r069 import meet69
        chosen=landing63.place(kb.right,i,shaped)
        if not (probe or omitted):chosen=meet69.prepare(kb.right,i,chosen)
        kb.commit(chosen,i,end)""")
    edit(reader,'from r025 import bar25,guard25','from r025 import bar25,guard25\nfrom r069 import plan69')
    edit(reader,'@perform54.compose(_LOCK)','@perform54.compose(_LOCK)\n@plan69.voiced')
    edit(p/'play.py','    env.clock33=clock33;env.octave33=octave33',"""    from r069 import plan69
    env.clock33=plan69.reserve(env,clock33)
    env.octave33=octave33""")
    flow=p/'r054/flow54.py'
    edit(flow,"        part,ring=hold66.play(p,i,bass,keys,times,pitches,part,contacts,request,incoming,contour['parts64'])\n",'')
    edit(flow,'**contour,ring66=ring,times=times','**contour,times=times')
    edit(flow,'        return bass+part',"""        from r069 import brush69
        selected=p.log[-1]['flow54']
        part=brush69.place(p,i,bass,selected,part)
        part,selected['ring66']=hold66.play(p,i,bass,keys,selected['times'],selected['pitches'],
            part,selected,request,incoming,contour['parts64'])
        return bass+part""")
    hold=p/'r066/hold66.py'
    edit(hold,'def windows(seed,event,mpb,times,pitches,extra,incoming):',
              'def windows(seed,event,mpb,times,pitches,extra,incoming,brush=None):')
    edit(hold,'        if incoming and j==2:continue',"""        # Each stroke in a brush already gathers all three notes.
        # A prolonged hold through its lift would erase the reversal.
        if brush and brush['index']<=j<=brush['index']+10:continue
        if incoming and j==2:continue""")
    edit(hold,"contacts['extra62'],incoming):","contacts['extra62'],incoming,contacts.get('brush69')):")
    edit(hold,"f['extra62'],f['incoming']))","f['extra62'],f['incoming'],f.get('brush69')))")
    perf=p/'r054/perform54.py'
    edit(perf,'        measured=[]','        measured=[]\n        repeats=set()')
    edit(perf,"""            guide64.verify(p['seed'],j,part,seq)
            from r066 import hold66
            hold66.verify(p['seed'],j,part,ns,round(ms(a,a+1)*960000),a,b)""",
        """            from r069 import brush69
            brush69.verify(p['seed'],j,part,seq,ns,round(ms(a,a+1)*960000),a,b,repeats)""")
    edit(perf,'and all(m!=n or bridge and','and all(m!=n or (t,m) in repeats or bridge and')
    edit(perf,"                        if str(exc) in ('changed moving part',", """                        if flow and not flow.get('rest69') and q is not None and any(
                                (v.get('flow54')or{}).get('brush69') for v in q['voicelines']):
                            attempts.insert(0,(dict(flow,rest69=True),last))
                        elif str(exc) in ('changed moving part',""")
    note=p/'README.md'
    note.write_text('# R069 · A brush inside the moving line\n\nOne reader. A short brush may reverse a compact sweep twice before continuing. Keep the written seventh and the bass together. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'069')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r069/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

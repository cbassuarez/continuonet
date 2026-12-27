"""Guard a release on the actual cadential support and permit a smaller return."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round060/player-8c05a98e33df.zip'
PIN='9529e292080c6fb400d2e447b433058e29c4b81fe1988117ddea5d2a956782f9'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r060/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r061'
    (dest/'physical').mkdir(parents=True)
    arrival=dest/'arrival61.py'
    for src,target,h in [('arrival/arrival61.py',arrival,'4423fd430acf00c5df31ed9b86ce9bd7e0a37b585d660c1334f2fcefb322f763'),
            ('physical/reduced61.py',dest/'physical/reduced61.py','26d6e9c09a10221c963fc2b9cb66700f71765eb3c183dd32d9c730d6babd2b5a')]:
        assert sha256((D/src).read_bytes()).hexdigest()==h
        shutil.copyfile(D/src,target)
    empirical=json.loads((D/'bass/inventory.json').read_bytes())['both']
    coverage=empirical['pooled']
    assert coverage['n']>=10 and coverage['players']>=3 and sum(bool(r['n'])for r in empirical['work'].values())>=2
    lo,hi=coverage['frac'][::4]
    edit(arrival,"            if h==0:\n                if any",f"""            if h==0:
                # Only the observed range on long semitone descents.
                span=time(z)-time(a)
                if (p['instrument']!='harpsichord' or span<1500*MS or
                    not {lo} <= (time(stop)-time(a))/span <= {hi}):break
                if any""")
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R060','ContinuoNet R061'),('def round060(','def round061('),
        ('round059 = round060','round059 = round060 = round061'),
        ('verified60 = verified59','verified61 = verified60 = verified59'),("model='R060'","model='R061'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R060'", "trace['model']!='R061'")
    edit(st,'untreated R060 reference','untreated R061 reference')
    edit(st,"    i, start = change['slot'], change['cut']", """    if 'reduced61' in change:
        from r061.physical import reduced61
        return reduced61.observe(p,ledger,mode,change)
    i, start = change['slot'], change['cut']""")
    edit(p/'r048/upper48.py','    return strokes24.guarded(p,allowed,check,**choice)',"""    q=strokes24.guarded(p,allowed,check,**choice)
    from r061.physical import reduced61
    return reduced61.after(p,q,check)""")
    join=p/'r029/join29.py'
    edit(join,'                from r054 import support54','                from r054 import support54\n                from r061 import arrival61')
    edit(join,'return support54.apply(first)','return arrival61.apply(support54.apply(first))')
    edit(join,'supported=support54.apply(p)','supported=arrival61.apply(support54.apply(p))')
    note=p/'README.md'
    note.write_text('# R061 · Supported approaches and returning strokes\n\nLocal research. All R060 credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'061')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r061/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)

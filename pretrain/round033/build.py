"""One player. No UI branch and no title inference on ordinary requests."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='77a7e48f9af4ec6aa5306d70cec829e0b9ea48dadc98c770f97e78ae44604169'
PARENT=ROOT/'local/round031/player-a3989ae6308c.zip'

def stage(player,repair=False):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R031')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r031/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r033'
    folder.mkdir()
    report=json.loads((HERE/'results.json').read_bytes())
    for k,name in (('runtime','pulse33.py'),('weights','pulse33.json'),(None,'music33.py')):
        if k:assert report[k]==sha256((HERE/name).read_bytes()).hexdigest()
        shutil.copyfile(HERE/name,folder/name)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R031','ContinuoNet R033')
    edit(reader,'def round031(','def round033(')
    edit(reader,'round030 = round031','round030 = round031 = round033')
    edit(reader,'verified31 = verified30','verified33 = verified31 = verified30')
    edit(reader,"model='R031'","model='R033'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R031'","trace['model']!='R033'")
    edit(stroke,'untreated R031 reference','untreated R033 reference')
    edit(reader,'from r025 import bar25,guard25','from r025 import bar25,guard25\nfrom r033 import music33')
    edit(reader,"    packet = dict(config=config, style=priority.dance(style), placement='free')",
         """    dance,other=music33.select(upper,style,config.get('meter',3))
    if not dance:
        upper=other
    packet = dict(config=config, style='unspecified' if dance else priority.dance(style), placement='free')""")
    # The new profile is local to attack placement. Keep planning and repair active.
    edit(reader,"(remember,stroke,pince,opening,upper,repeat))\n            try:",
                "(remember,stroke,pince,opening,other,repeat))\n            try:")
    edit(reader,'bar25.policy(upper), echo25.policy(repeat):',
                'bar25.policy(other), echo25.policy(repeat), music33.policy(dance):')
    edit(reader,'    if upper is not None:\n        result[\'bar25\']=bar25.verify(p,upper)',
        """    if dance:
        result['pulse33']=music33.verify(p,dance)
    elif upper is not None:
        result['bar25']=bar25.verify(p,upper)""")
    edit(player/'play.py','    lead=bar25.lead(kb.right,i,events,quiet or probe or omitted)',
         '''    from r033 import music33
    lead=music33.lead(kb.right,i,events,quiet or probe or omitted)
    if lead is None:
        lead=bar25.lead(kb.right,i,events,quiet or probe or omitted)''')
    edit(player/'play.py','        projected=bar25.project(kb.right,i,projected,quiet or probe)',
         '''        projected=bar25.project(kb.right,i,projected,quiet or probe)
        projected=music33.project(kb.right,i,projected,quiet or probe)''')

    if repair:
        shutil.copyfile(HERE/'commit33.py',folder/'commit33.py')
        finger=player/'voice15.py'
        edit(finger,'from keybed import MS','from keybed import MS\nfrom r033 import commit33')
        edit(finger,"if (y==bounds[j] and m in self.env.leave[j]|self.env.carry[j] or",
             "if (commit33.required(r,x,m) or y==bounds[j] and m in self.env.leave[j]|self.env.carry[j] or")
        edit(finger,"if n['hand']=='R' and n['m'] not in endfixed and n['u']>b-",
             "if n['hand']=='R' and not commit33.required(row,n['a'],n['m']) and n['m'] not in endfixed and n['u']>b-")
        edit(finger,"if (u and max(a,n['a'])+kb.ticks(.038)<=u<n['u'] and",
             "if (u and not commit33.required(row,n['a'],n['m']) and max(a,n['a'])+kb.ticks(.038)<=u<n['u'] and")
        edit(finger,"if h==2 and (y<=a or (m in endfixed and y>=b)",
             "if h==2 and (commit33.required(row,x,m) or y<=a or (m in endfixed and y>=b)")

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--original'])
    print(seal(lambda path:stage(path,not sys.argv[1:]),ROOT/'local/round033',PIN,'033'))

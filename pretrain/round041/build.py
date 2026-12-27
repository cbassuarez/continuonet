"""One-sided timing limits and feedback from the completed voice."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='3eac4387a24716b788807428c470fc25ec4f57c167b626b1d2fac4d9383d8940'
PARENT=ROOT/'local/round040/player-bde17aab1ec4.zip'
WORK=ROOT/'local/round041'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R040')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r040/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r041'
    folder.mkdir()
    shutil.copyfile(HERE/'listen41.py',folder/'listen41.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R040','ContinuoNet R041')
    edit(reader,'def round040(','def round041(')
    edit(reader,'round039 = round040','round039 = round040 = round041')
    edit(reader,'verified40 = verified39','verified41 = verified40 = verified39')
    edit(reader,"model='R040'","model='R041'")
    edit(reader,'''    data = assess10.encode(p)
    trace = p['round024']
    if sha256(data).hexdigest() != trace['sha256'] or ledger24.evidence(p)!=trace['evidence']:''',
        '''    trace = p['round024']
    if ledger24.evidence(p)!=trace['evidence']:
        raise ValueError('Performance or evidence changed after verification')
    data = assess10.encode(p)
    if sha256(data).hexdigest() != trace['sha256']:''')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R040'","trace['model']!='R041'")
    edit(stroke,'untreated R040 reference','untreated R041 reference')
    rule=player/'r040/return40.py'
    edit(rule,'return round(n*UNIT/g.scale)','return (n*UNIT+g.scale-1)//g.scale')
    edit(rule,"    heard=q['voicelines'][g.slot]['heard20']",'''    joint=max(ticks(n)[0] for n in g.moving.values())
    need(g.time(notes[0][1])-g.time(joint)>=150*UNIT and
         g.time(notes[-1][1])-g.time(notes[-1][0])>=100*UNIT,'short outer note')
    heard=q['voicelines'][g.slot]['heard20']
    seen=q['voicelines'][g.slot].get('heard41')
    need(seen and seen['steps']==route['steps'] and heard['voice']==seen['rank']==route['rank']
         and heard['family']==seen['family'] and heard['activity']==2,'uncertain voice')''')
    voice=player/'voice20.py'
    edit(voice,'        remembered=(y,k,bodies)','''        v=self.env.path[i]
        home=bodies[0][2] if bodies else g['keys'][0] if g else v[-1]
        r=min(range(len(v)),key=lambda r:(abs(v[r]-home),-r))
        if row.get('type')=='return40':
            from r041.listen41 import heard
            observed=heard(row,kb.notes[self.initial:],v,self.a,self.b)
            if observed:
                row['heard41']=dict(observed,earlier=dict(activity=y,family=k,voice=r))
                y,k,r=2,observed['family'],observed['rank']
        remembered=(y,k,bodies)''')
    edit(voice,"""        v=self.env.path[i]
        home=bodies[0][2] if bodies else g['keys'][0] if g else v[-1]
        r=min(range(len(v)),key=lambda r:(abs(v[r]-home),-r))
        self.past20.add""","""        self.past20.add""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'041'))

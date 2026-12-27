"""Carry the same minimum release through the local and global finger searches."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='f9a231b02e526dd382467725d28baf17348c6da779c44b5ac29b37b1ce8966c4'
PARENT=ROOT/'local/round033/player-646faf48671a.zip'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R033')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r033/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r034'
    folder.mkdir()
    shutil.copyfile(HERE/'commit34.py',folder/'commit34.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R033','ContinuoNet R034')
    edit(reader,'def round033(','def round034(')
    edit(reader,'round031 = round033','round031 = round033 = round034')
    edit(reader,'verified33 = verified31','verified34 = verified33 = verified31')
    edit(reader,"model='R033'","model='R034'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R033'","trace['model']!='R034'")
    edit(stroke,'untreated R033 reference','untreated R034 reference')
    finger=player/'voice15.py'
    edit(finger,'from r033 import commit33','from r034 import commit34')
    edit(finger,'protected=set();minimum={};bounds=self.bounds15',
         'protected=set();minimum={};bounds=self.bounds15\n        promised=commit34.promises(self.log)')
    edit(finger,'        if i in self.early15:',"""        # Previous obligations end no later than a. Keep early, ordered
        # and local lifts on this side of the cut and honor this row.
        promised=commit34.promises((row,))
        if i in self.early15 and b-kb.ticks(.146)>=a:""")
    edit(finger,'if (commit33.required(r,x,m) or y==bounds[j]',"""limit=promised.get((x,m),0)
            if (limit>=y or y==bounds[j]""")
    edit(finger,'minimum[key]=max(a+self.kb.ticks(.045),','minimum[key]=max(limit,a+self.kb.ticks(.045),')
    edit(finger,"not commit33.required(row,n['a'],n['m']) and n['m'] not in endfixed",
                "promised.get((n['a'],n['m']),0)<=b-kb.ticks(.146) and n['m'] not in endfixed")
    edit(finger,"if (u and not commit33.required(row,n['a'],n['m']) and",
                "if (u and u>=promised.get((n['a'],n['m']),0) and")
    edit(finger,'commit33.required(row,x,m) or y<=a','promised.get((x,m),0)>=y or y<=a')
    edit(finger,'        repairs=fingers15.releases(ns,self.tempo15,960,protected=protect,cut=',"""        for x,y,m,h in ns:
            if h==2 and (limit:=promised.get((x,m),0)):
                floor[x,m,h]=max(floor.get((x,m,h),0),limit)
        repairs=fingers15.releases(ns,self.tempo15,960,protected=protect,cut=""")
if __name__=='__main__':
    print(seal(stage,ROOT/'local/round034',PIN,'034'))

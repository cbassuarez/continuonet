"""Verify one-pass end serialization and the projected end of the keyboard schedule."""
import json,sys,os,tempfile,subprocess
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/'dev'))
import serve

def check(player):
    site=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io')).resolve()
    lab=site/'public'/serve.LAB.strip('/')
    with tempfile.TemporaryDirectory() as work:
        files,_,info=serve.snapshot(site,player,Path(work),whole=True)
    assert info==json.loads((D/'routes.json').read_bytes())['info']
    scripts=[(lab/'script.js').read_text(),files['plain/script.js'].decode(),files['script.js'].decode()]
    out=json.loads(subprocess.check_output(['node',str(D/'ending.mjs'),str(lab)],input=json.dumps(scripts).encode()))
    os.chdir(player)
    sys.path.insert(0,str(player))
    b={}
    exec(files['bridge.py'],b)
    for case in out['tests']:
        r=json.loads(b['realize'](json.dumps(case['trial'])))
        assert not r.get('error'),r
        j=r['bass'][-1]
        keys=case['keys']=sorted(n[0] for n in r['notes'] if n[1]<r['length'] and j<n[2])
        label=case['last'].split('*')[0]
        if label=='C3:t.s.':assert keys==[48]
        if label=='C3:unis.':assert keys==[48,60]
        if label=='C3:s.a.':assert keys==[48]
    out.update(session=info['session'],server=sha256(Path(serve.__file__).read_bytes()).hexdigest())
    print(out['counts'],[(r['last'],r['keys']) for r in out['tests']])
    (D/'ending.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':check(Path(sys.argv[1]).resolve())

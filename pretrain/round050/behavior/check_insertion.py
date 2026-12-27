"""Check one exact seven-line R050 insertion against archived R049 serializer jobs."""
from pathlib import Path
import sys,ast,json,subprocess,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from freeze50 import HERE,DEV,SITE,sha,previous_server,lock,filehash,pins
sys.path.insert(0,str(DEV))
import sequence
NEW='54cb0264e1db8e630dd48f85395902655d331528e67f341eed63976380f8d576'


def edit(files,name,before,after):
    s=files[name].decode()
    assert s.count(before)==1
    files[name]=s.replace(before,after).encode()


def main():
    old=previous_server()
    assert pins()==json.loads((HERE/'lock.json').read_bytes())['pins']
    delta=(HERE/'serve-insertion.txt').read_bytes()
    marker=b"    original['script.js'] = files['script.js']"
    assert old.count(marker)==1 and len(delta.splitlines())==7
    new=old.replace(marker,delta+marker)
    assert sha(new)==NEW and new.count(delta)==1 and new.replace(delta,b'')==old
    assert not (HERE.parents[2]/'local/round049/player-cc01b511a8f3/r050/style50.py').exists()
    # Resolve only the pinned edits' string literals. Do not import or start either server.
    branch,=ast.parse('def verify():\n'+delta.decode()).body[0].body
    edits=[tuple(ast.literal_eval(x) for x in row.value.args[1:]) for row in branch.body[:2]]
    assert branch.test.func.attr=='is_file' and len(edits)==2
    files={name:(SITE/name).read_bytes() for name in ('script.js','bridge.py')}
    sequence.transport(files,edit)
    for args in edits:edit(files,*args)
    observed=json.loads((HERE/'wire.json').read_bytes())
    code=(HERE/'wire.mjs').read_text().replace('dirname(fileURLToPath(import.meta.url))',json.dumps(str(HERE)))
    code=code.replace("const script=read(resolve(site,'script.js'),'utf8');","const script=read(0,'utf8');")
    trial=json.loads(subprocess.check_output(['node','--input-type=module','-e',code,'test',str(SITE)],input=files['script.js']))
    n=0
    for a,b in zip(observed,trial,strict=True):
        for k in ('automatic','bpm','fixed'):
            for style,x,y in zip(a['genres'],a[k],b[k],strict=True):
                assert y==dict(x,style=style)
                n+=1
    report=dict(before=sha(old),after=sha(new),delta=sha(delta),profiles=3,labels=4,checked=n,
                adapter=sha(files['bridge.py']),check=filehash(Path(__file__)))
    lock(HERE/'insertion.json',(json.dumps(report,indent=1)+'\n').encode())
    print(n,'matched jobs, only style added. Checkout matches pinned insertion:',filehash(DEV/'serve.py')==NEW)


if __name__=='__main__':main()

"""Re-evaluate only configuration and native bridge, never the site or dev server."""
import sys,json,ast,subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'behavior'
sys.path.insert(0,str(BASE))
import run
from freeze50 import sha,filehash,SITE,DEV,ROOT,pins,lock,previous_server
from check_insertion import NEW,edit
from capture import encode
OUT=ROOT/'local/round050/dispatch'
PLAYER=ROOT/'local/round050/player-6e58f7de94af'
ARCHIVE='e6a92a90f964bddeca40fd9a7005a5454688708e02c7f2b83783f4bd3ef4d691'
PRIOR='8f97d315deb127478d16546ff4b7418582844edade09ac323059a32806498cba'
CONTROL='ec75a9ad81cfc508ba8f3feaacbdc5714da73fd0973fe0a7115cf9f584a80611'


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    assert filehash(BASE/'lock.json')==run.LOCK and (PLAYER/'r050/style50.py').is_file()
    spec=json.loads((BASE/'lock.json').read_bytes())
    assert pins()==spec['pins'] and filehash(BASE/'wire.json')==spec['wire']
    assert filehash(PLAYER.with_suffix('.zip'))==ARCHIVE and filehash(run.OUT/'records.json')==PRIOR
    marker=b"    original['script.js'] = files['script.js']"
    delta=(BASE/'serve-insertion.txt').read_bytes()
    assert sha(previous_server().replace(marker,delta+marker))==NEW
    branch,=ast.parse('def verify():\n'+delta.decode()).body[0].body
    files={n:(SITE/n).read_bytes() for n in ('script.js','bridge.py')}
    run.sequence.transport(files,edit)
    assert sha(files['bridge.py'])==CONTROL==sha(run.BRIDGE)
    for row in branch.body[:2]:
        edit(files,*[ast.literal_eval(x) for x in row.value.args[1:]])
    code=(BASE/'wire.mjs').read_text().replace('dirname(fileURLToPath(import.meta.url))',json.dumps(str(BASE)))
    code=code.replace("const script=read(resolve(site,'script.js'),'utf8');","const script=read(0,'utf8');")
    raw=subprocess.check_output(['node','--input-type=module','-e',code,'test',str(SITE)],input=files['script.js'])
    tasks=[]
    for old,new in zip(json.loads((BASE/'wire.json').read_bytes()),json.loads(raw),strict=True):
        for style,x,y in zip(old['genres'],old['fixed'],new['fixed'],strict=True):
            assert y==dict(x,style=style)
            assert 2*len(y['text'].replace('|',' ').split())+1<=32
            tasks.append(dict(index=len(tasks),line=old['id'],label=style,cfg=y))
    assert len(tasks)==64
    return tasks


def start():
    run.PLAYER=PLAYER
    run.start()


def dispatch(job):
    import priority
    mode=job['variant']
    label=job['label']
    cfg=job['cfg'] if mode=='opening' else dict(job['cfg'],continuation=dict(keep=None))
    original=run.inspect
    def examine(p,wire,fixed):
        data=original(p,wire,fixed)
        labels=Counter()
        placed=Counter()
        slots=set()
        coeff=[]
        weights=priority.load()
        for i,line in enumerate(p['voicelines']):
            for entry in line.get('priority05',()):
                for score in entry['scores']:
                    site=score['site']
                    detail=priority.score(weights,site)
                    assert detail==score['parts']
                    labels[site['style']]+=1
                    slots.add(i)
                    value=detail['total']-priority.score(weights,dict(site,style='unspecified'))['total']
                    coeff.append(value)
                    if entry['applied']:placed[site['style']]+=1
        data.update(prior_labels=dict(labels),applied=dict(placed),placement_slots=sorted(slots),
                    nonzero=sum(abs(x)>1e-9 for x in coeff),weights=sum(x.startswith(label+' ') for x in weights['meter']))
        return data
    with patch.object(run,'inspect',examine):
        result=run.one('bridge',cfg,label)
    return dict(job,value=result)


def main():
    tasks=jobs()
    OUT.mkdir(exist_ok=True,parents=True)
    todo=[dict(job,variant=arm) for arm in ('opening','empty') for job in tasks]
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=start) as pool:
        for k,row in enumerate(pool.map(dispatch,todo)):
            rows.append(row)
            if row['value']['status']!='played' and k<8:print(k,str(row['value'])[-480:],flush=True)
            if (k+1)%16==0:print('done',k+1,rows[-1]['value'].get('prior_labels'),flush=True)
            if k==63:lock(OUT/'opening.json',encode(rows))
    body=encode(dict(player=ARCHIVE,adapter=NEW,bridge=CONTROL,baseline=PRIOR,driver=filehash(Path(__file__)),rows=rows))
    lock(OUT/'records.json',body)
    print(sha(body))


if __name__=='__main__':main()

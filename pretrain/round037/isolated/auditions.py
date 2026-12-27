"""Compare the same arrival three ways. The isolated edits are saved schedules only."""
import json,os,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from round037.settled import check as c
load=lambda f:json.loads(f.read_bytes())

def main():
    src=list(c.sources())
    results=load(HERE.parent/'settled/results.json')
    tryfile=c.LOCAL/'trials.json'
    trials=load(tryfile)['rows']
    assert c.digest(json.dumps(trials,sort_keys=True,allow_nan=False).encode())==results['trials']
    old=load(HERE.parent/'takes.json')
    matched={(r['panel'],r['index'],r['slot']):name.removesuffix('-still')
        for name,r in old['cases'].items() if name.endswith('-still')}
    os.chdir(c.PLAYER)
    sys.path.insert(0,str(c.PLAYER))
    import reader,record,keyaudit,acoustics11,assess10
    folder=c.LOCAL.parent/'takes-isolated'
    folder.mkdir(parents=True,exist_ok=True)
    book=dict(checkpoint=old['checkpoint'],cases={},probes=[],comparisons={},studyOnly=True,turns={})
    saved=dict(checkpoint=old['checkpoint'],takes={})
    for row in trials:
        key=(row['panel'],row['index'],row['slot'])
        if key not in matched or 'selected' not in row:continue
        tag=matched[key]
        cfg,base,slots=next(rec for rec in src if (rec[1]['group'],rec[1]['index'])==key[:2])
        p=reader.chains(**cfg)
        before=reader.verified36(p)
        assert c.digest(before)==old['cases'][tag+'-still']['sha256']
        raw=keyaudit.decode(before)
        g=c.original(p,key[2],raw)
        a=row['attempts'][row['selected']]
        role=a['role']
        candidate,notes=c.propose(p,g,role,a['sign'])
        main=(*c.ticks(g.moving[role]),g.moving[role]['m'],2)
        data=assess10.encode(candidate)
        decoded=keyaudit.decode(data)
        assert keyaudit.scan(*decoded)['passed'] and c.digest(data)==a['midi']
        assert list(c.pin(candidate,main,notes,decoded))==a['fingers']
        c.validate(p,candidate,g,main,notes,raw,data)
        assert reader.verified36(p)==before
        sec=record.clock(p)[1]
        tags=[]
        for name,music,encoded in [('still',p,before),('turn',candidate,data)]:
            id=tag+'-'+name
            tags.append(id)
            take=dict(rounds=cfg['passes'],bass=[sec(t) for m,t,*_ in music['bass']],length=sec(music['length']),
                      notes=[[n['m'],sec(n['on']),sec(n['end']),int(o)] for n,o in
                             zip(music['actions'],acoustics11.registered(music),strict=True)])
            saved['takes'][id]=dict(config=cfg,take=take,editorial=name=='turn')
            (folder/(id+'.mid')).write_bytes(encoded)
            book['cases'][id]=dict(seed=p['seed'],events=len(take['bass']),contacts=len(take['notes']),
                sha256=c.digest(encoded),instrument=p['instrument'])
        book['turns'][tag]=dict(a,start=sec(g.t/960),alternate=sec(notes[1][0]/960),resume=sec(notes[2][0]/960))
        book['probes'].append([*tags,key[2],0,round(a['length_ms']/1000-.08,4),cfg['instrument']])
        print(tag,role,book['turns'][tag]['alternate'],notes)
    assert len(book['turns'])==3
    (folder/'source.json').write_text(json.dumps(saved)+'\n')
    subprocess.run(['node',str(HERE.parents[1]/'round024/pack.mjs'),str(folder.parent/'isolated')],check=True)
    packed=load(folder/'links.json')
    book['fragments']=packed['takes']
    book['rounding_ms']=packed['maxErrorMs']
    for name in book['turns']:
        assert book['fragments'][name+'-still']==old['fragments'][name+'-still']
    (HERE/'takes.json').write_text(json.dumps(book,indent=1)+'\n')
if __name__=='__main__':main()

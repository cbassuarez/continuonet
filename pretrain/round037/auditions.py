"""Recapture each successful native proposal. Verify decision, earlier contacts and stored hashes."""
from pathlib import Path
import sys,json,subprocess
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import invite
from invite import batch,replay,PLAYER
LOCAL=HERE.parents[1]/'local/round037'
read=lambda f:json.loads(f.read_bytes())

def main():
    expected=read(HERE/'results.json')
    assert all(replay.file(HERE/k)==v for k,v in expected['pins'].items())
    tasks=list(batch.cases())
    pins=replay.setup(PLAYER,list(replay.requests()))
    import reader,record,acoustics11
    assert pins['archive']==expected['archive']
    out=LOCAL/'takes-study'
    out.mkdir(parents=True,exist_ok=True)
    src=dict(checkpoint=pins['checkpoint'],takes={})
    study=dict(checkpoint=pins['checkpoint'],studyOnly=True,probes=[],cases={},comparisons={},timings={})
    native=invite.assess
    for chosen in expected['cases']:
        if not chosen['accepted']:continue
        pair=[]
        job,=[j for j in tasks if (j['index'],j['group'])==(chosen['index'],chosen['panel'])]
        def capture(b,p,req,i):
            result=native(b,p,req,i)
            if i==chosen['slot']:pair.extend([b,p])
            return result
        with patch.object(invite,'assess',capture):
            rows=invite.run(job)
        assert chosen in json.loads(replay.encode(rows)) and len(pair)==2
        q=job['item']['cfg']
        slot=chosen['slot']
        name='answer-'+q['instrument']+'-'+str(chosen['index'])
        sec=record.clock(pair[0])[1]
        start=sec(chosen['tick']/960)
        end=sec((chosen['tick']+chosen['length'])/960)
        names=[]
        for arm,p in zip(('still','moving'),pair,strict=True):
            tag=name+'-'+arm
            names.append(tag)
            raw=reader.verified36(p)
            digest=replay.hash_bytes(raw)
            assert digest==chosen['original' if arm=='still' else 'midi']
            (out/(tag+'.mid')).write_bytes(raw)
            take=dict(rounds=q['passes'],bass=[sec(t) for m,t,*_ in p['bass']],length=sec(p['length']),
                      notes=[[a['m'],sec(a['on']),sec(a['end']),int(o)] for a,o in
                             zip(p['actions'],acoustics11.registered(p),strict=True)])
            src['takes'][tag]=dict(config=q,take=take,diagnostic=arm=='moving')
            study['cases'][tag]=dict(contacts=len(take['notes']),events=len(take['bass']),sha256=digest,
                  panel=chosen['panel'],index=chosen['index'],seed=p['seed'],slot=slot,instrument=q['instrument'])
        # Keep measurement before the following bass, since its realization can change.
        study['probes'].append([*names,slot,0,round(end-start-.08,4),q['instrument']])
        changes={}
        for label,p in zip(names,pair):
            changes[label]=[[a['m'],round(sec(a['on'])-start,4),round(sec(a['end'])-start,4)]
                for a in p['actions'] if a['hand']=='R' and start<=sec(a['on'])<end]
        study['timings'][name]=dict(start=start,end=end,hands=changes,first_outside=sec((chosen['tick']+chosen['first_outside'])/960))
        print(name,start,end,changes)
    assert len(src['takes'])==8
    (out/'source.json').write_text(json.dumps(src)+'\n')
    subprocess.run(['node',str(HERE.parent/'round024/pack.mjs'),str(LOCAL/'study')],check=True)
    packed=read(out/'links.json')
    study['fragments']=packed['takes']
    study['rounding_ms']=packed['maxErrorMs']
    (HERE/'takes.json').write_text(json.dumps(study,indent=1)+'\n')

if __name__=='__main__':main()
